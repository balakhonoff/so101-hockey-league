"""One source for the Markdown standings and the interactive head-to-head table."""

from html import escape

RL = "Ricochet RL"

STYLE = {
    "Static": "Holds the center of the goal",
    "Follower": "Follows the puck's current position",
    "Predictor": "Predicts the intercept, including bounces",
    "Striker": "Winds up and sweeps at slow pucks",
    "Sniper": "Angles the rebound toward a corner",
    "PlannerPro": "Accounts for motor lag and covers the next shot",
    "Punch": "Adds a 15 mm forward strike near contact",
}


class Scoreboard:
    def __init__(self, pairs):
        self.scores = {}
        for a, b, w, losses, draws, *_ in pairs:
            self.scores[a, b] = (w, losses, draws)
            self.scores[b, a] = (losses, w, draws)
        players = {a for a, _ in self.scores}
        self.totals = {
            a: tuple(map(sum, zip(*(self.scores[a, b] for b in players if b != a))))
            for a in players
        }
        self.order = sorted(players, key=lambda p: (-self.margin(p), p))

    def margin(self, p):
        wins, losses, _ = self.totals[p]
        return wins - losses

    def comparison(self, challenges):
        if not challenges:
            return self.order, self.scores
        if set(challenges) != set(self.order):
            raise ValueError("Each league player needs a Ricochet RL series")
        scores = self.scores.copy()
        for name, (wins, losses, draws) in challenges.items():
            scores[RL, name] = wins, losses, draws
            scores[name, RL] = losses, wins, draws
        return [RL, *self.order], scores

    def markdown(self, challenges=None):
        order, scores = self.comparison(challenges)
        lines = [
            "## Wins minus losses",
            "",
            "| Strategy | What it does | Wins | Losses | Difference | Draws |",
            "|:---|:---|---:|---:|---:|---:|",
        ]
        for p in self.order:
            w, l, d = self.totals[p]
            lines.append(
                f"| {p} | {STYLE[p]} | {w:,} | {l:,} | **{self.margin(p):+,}** | {d:,} |"
            )
        if challenges:
            lines += ["", "## Ricochet RL vs the seven league players", "",
                      "Each row counts wins and losses for **Ricochet RL** in local MuJoCo. The cloud standings above use a separate schedule.", "",
                      "| Opponent | Wins | Losses | Difference | Draws |",
                      "|:---|---:|---:|---:|---:|"]
            for name in self.order:
                w, l, d = challenges[name]
                lines.append(f"| {name} | {w:,} | {l:,} | **{w-l:+,}** | {d:,} |")
        lines.extend(["", "## Head-to-head", ""])
        if challenges:
            lines.extend(["Ricochet RL row and column · local MuJoCo (4,000 rallies scheduled per pairing). All other pairings · Cyberwave cloud (1,600 each).", ""])
        lines.extend(
            [
                "Read across a row. Each cell shows **wins–losses** against the column opponent. Bold scores mark a winning record. Draws are omitted.",
                "",
                "| Strategy | " + " | ".join(order) + " |",
                "|:---|" + "---:|" * len(order),
            ]
        )
        for p in order:
            cells = []
            for other in order:
                if p == other:
                    cells.append("—")
                    continue
                w, l, _ = scores[p, other]
                cells.append(f"**{w}–{l}**" if w > l else f"{w}–{l}")
            lines.append(f"| {p} | " + " | ".join(cells) + " |")
        return "\n".join(lines)

    def html(self, challenges=None):
        order, scores = self.comparison(challenges)
        lines = [
            '<div class="scroll"><table class="standings" aria-label="Ranked by wins minus losses">',
            '<thead><tr><th scope="col">Strategy</th><th scope="col">Wins</th><th scope="col">Losses</th><th scope="col">Difference</th><th scope="col">Draws</th></tr></thead><tbody>',
        ]
        for p in self.order:
            w, l, d = self.totals[p]
            lines.append(
                f'<tr><th scope="row">{p}<small>{escape(STYLE[p])}</small></th><td>{w:,}</td><td>{l:,}</td><td class="diff">{self.margin(p):+,}</td><td>{d:,}</td></tr>'
            )
        lines.append("</tbody></table></div>")
        if challenges:
            won = sum(w > l for w, l, _ in challenges.values())
            lines.extend([
                '<h3 id="rl-results">Ricochet RL vs the seven league players</h3>',
                f'<p><b>{won} / {len(challenges)} SERIES WON</b> Wins and losses below are for Ricochet RL. Each opponent faced it in 2,000 starts, played from both sides in local MuJoCo on the Cyberwave scene.</p>',
                '<div class="scroll"><table class="duels" aria-label="Ricochet RL results in local MuJoCo">',
                '<thead><tr><th scope="col">Opponent</th><th scope="col">Wins</th><th scope="col">Losses</th><th scope="col">Difference</th><th scope="col">Draws</th></tr></thead><tbody>',
            ])
            for name in self.order:
                w, l, d = challenges[name]
                lines.append(f'<tr><th scope="row">{name}</th><td>{w:,}</td><td>{l:,}</td><td class="diff">{w-l:+,}</td><td>{d:,}</td></tr>')
            lines.append("</tbody></table></div>")
        lines.append('<h3 id="head-to-head">Head-to-head</h3>')
        if challenges:
            lines.append('<p><b>Ricochet RL row and column</b> Local MuJoCo · 4,000 rallies scheduled per pairing. All other cells use the Cyberwave cloud tournament · 1,600 per pairing. Counts exclude invalid pairs.</p>')
        lines.extend(
            [
                "<p>Read across a row for wins–losses against each opponent. Select a score to see the draws.</p>",
                '<div class="scroll" role="region" aria-label="All matchups" tabindex="0">',
                '<table class="matrix" aria-labelledby="head-to-head">',
                '<thead><tr><th scope="col">Strategy</th>'
                + "".join(f'<th scope="col">{p}</th>' for p in order)
                + "</tr></thead><tbody>",
            ]
        )
        for p in order:
            lines.append(f'<tr><th scope="row">{p}</th>')
            for other in order:
                if p == other:
                    lines.append('<td class="self">—</td>')
                    continue
                w, l, d = scores[p, other]
                kind = "win" if w > l else ("loss" if w < l else "tie")
                label = f"{p} vs {other} · {w} wins, {l} losses, {d:,} draws"
                if challenges:
                    label += " · Local MuJoCo" if RL in (p, other) else " · Cyberwave cloud"
                lines.append(
                    f'<td class="{kind}"><button type="button" aria-pressed="false" aria-label="{label}">{w}–{l}</button></td>'
                )
            lines.append("</tr>")
        lines.extend(
            [
                "</tbody></table></div>",
                '<output id="matchup" aria-live="polite"></output>',
            ]
        )
        return "\n".join(lines)
