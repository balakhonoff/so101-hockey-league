// Short-horizon approximation in rink units, independent of MuJoCo.
#include <algorithm>
#include <cmath>
using namespace std;
namespace {
const double dt = 1. / 300.;
struct Arc {
  double cx, cy, r, zero, lo, hi;
  double angle(double y) const {
    return asin((clamp(y, lo, hi) - cy) / r) - zero;
  }
};
// Radians and seconds. Fit a low-order response without reading the simulator.
struct State {
  double p, v;
  void step(double goal) {
    double torque = clamp(75 * (goal - p) - 3.55 * v, -3.5, 3.5);
    v += (torque - .1 * v) * dt / .065;
    p += v * dt;
  }
};
// Rink coordinates are 0.6 mm per unit. The delayed centre measurement
// excludes the puck radius (35 units) from each side of the rink.
struct Puck {
  double x, y, u, v;
  void step() {
    double damp = .998;
    x += u * dt;
    y += v * dt;
    u *= damp;
    v *= damp;
    if (y > 445 && v > 0) {
      v *= -.705;
      u *= .97;
      y = 445;
    }
    if (y < 35 && v < 0) {
      v *= -.705;
      u *= .97;
      y = 35;
    }
  }
};
double shot(double x, double y, double dx, double dy) {
  if (dx < 20)
    return -.7 + max(-1., dx / 500.);
  double vy = dy, rem = 694 - x;
  int banks = 0;
  double yg = y + vy / dx * rem;
  while ((yg > 445 || yg < 35) && banks < 6) {
    double bound = yg > 445 ? 445 : 35;
    yg = bound - (yg - bound) * .72;
    vy *= -.70;
    banks++;
  }
  double end = yg + 106 * vy / dx;
  double attack = clamp((dx - 500) / 1600., 0., 1.);
  double lateral = clamp((abs(dy) - 600) / 1250., 0., 1.);
  double good = clamp((146 - abs(end - 240)) / 85., 0., 1.);
  double safe = clamp((164 - abs(yg - 240)) / 60., 0., 1.);
  return (.5 + 1.0 * attack + .42 * good + .32 * safe + .1 * lateral) *
         clamp(dx / 950., .05, 1.);
}
} // namespace

extern "C" double intercept(const double *a, double *confidence) {
  Arc arc{a[0], a[1], hypot(a[2], a[3]), atan2(a[3], a[2]), a[4], a[5]};
  Puck raw{a[6], a[7], a[8], a[9]};
  State init{a[10], a[11]};
  // 44 ms until actuation. Propagate the two previously queued requests.
  for (int k = 0; k < 13; k++)
    init.step(k < 3 ? a[12] : a[13]);
  double best = -1e9, command = a[14];
  // Project the delayed noisy puck into a small fan of possible paths.
  constexpr int K = 5, N = 132;
  Puck trace[K][N];
  int last = 0;
  for (int b = 0; b < K; b++) {
    Puck puck = raw;
    double noise = a[15];
    if (b == 1)
      puck.v += noise;
    if (b == 2)
      puck.v -= noise;
    if (b == 3)
      puck.u += noise;
    if (b == 4)
      puck.u -= noise;
    // 67 ms of camera latency plus actuation delay.
    for (int q = 0; q < 33; q++)
      puck.step();
    for (int k = 0; k < N; k++) {
      trace[b][k] = puck;
      if (puck.x > 25)
        last = max(last, k);
      puck.step();
    }
  }
  if (last == 0) {
    *confidence = -1;
    return command;
  }
  // Compare the network target and 17 arc positions. Optionally start
  // a follow-through after one or more control frames. Only the current
  // request is returned. The next measurement triggers a fresh search.
  for (int j = -1; j <= 16; j++) {
    double dest =
        j < 0 ? a[14] : arc.angle(arc.lo + (arc.hi - arc.lo) * j / 16);
    for (int delay = 0; delay <= min(80, last - 10); delay += 10) {
      for (int dir = delay ? -1 : 0; dir <= (delay ? 1 : 0); dir += 2) {
        double end = dir ? arc.angle(dir > 0 ? arc.hi : arc.lo) : dest;
        if (delay && abs(dest - end) < .14)
          continue;
        State s = init;
        bool done[K] = {};
        int unresolved = K;
        double sum = 0, low = 9;
        for (int k = 0; k <= last && unresolved; k++) {
          double phi = s.p + arc.zero;
          double sx = arc.r * cos(phi), sy = arc.r * sin(phi);
          double x = arc.cx + sx, y = arc.cy + sy;
          for (int b = 0; b < K; b++) {
            if (done[b])
              continue;
            const auto &p = trace[b][k];
            double u = p.x - x, v = p.y - y, r = u * u + v * v;
            if (r > 85 * 85)
              continue;
            double inv = 1. / sqrt(max(1., r));
            u *= inv;
            v *= inv;
            double rel = (-s.v * sy - p.u) * u + (s.v * sx - p.v) * v;
            if (rel <= 0)
              continue;
            double power = 1.79 * rel;
            double val = shot(p.x, p.y, p.u + power * u, p.v + power * v);
            sum += val;
            low = min(low, val);
            done[b] = true;
            unresolved--;
          }
          s.step(k < delay ? dest : end);
        }
        // Penalize missed paths and large commands. Retain the worst case
        // in addition to the mean across the five velocity estimates.
        if (unresolved) {
          sum -= 2. * unresolved;
          low = min(-2., low);
        }
        double score = sum / K + .24 * low - .075 * abs(dest - init.p) -
                       .016 * (delay > 0);
        if (score > best) {
          best = score;
          command = dest;
        }
      }
    }
  }
  *confidence = best;
  return command;
}
