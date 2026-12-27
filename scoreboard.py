"""One source for the Markdown standings and the interactive head-to-head table."""

from html import escape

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

    def markdown(self):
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
        lines.extend(
            [
                "",
                "## Head-to-head",
                "",
                "Read across a row. Each cell shows **wins–losses** against the column opponent. Bold scores mark a winning record. Draws are omitted.",
                "",
                "| Strategy | " + " | ".join(self.order) + " |",
                "|:---|" + "---:|" * len(self.order),
            ]
        )
        for p in self.order:
            cells = []
            for other in self.order:
                if p == other:
                    cells.append("—")
                    continue
                w, l, _ = self.scores[p, other]
                cells.append(f"**{w}–{l}**" if w > l else f"{w}–{l}")
            lines.append(f"| {p} | " + " | ".join(cells) + " |")
        return "\n".join(lines)

    def html(self):
        lines = [
            '<div class="scroll"><table class="standings" aria-label="Ranked by wins minus losses">',
            '<thead><tr><th scope="col">Strategy</th><th scope="col">Wins</th><th scope="col">Losses</th><th scope="col">Difference</th><th scope="col">Draws</th></tr></thead><tbody>',
        ]
        for p in self.order:
            w, l, d = self.totals[p]
            lines.append(
                f'<tr><th scope="row">{p}<small>{escape(STYLE[p])}</small></th><td>{w:,}</td><td>{l:,}</td><td class="diff">{self.margin(p):+,}</td><td>{d:,}</td></tr>'
            )
        lines.extend(
            [
                "</tbody></table></div>",
                '<h3 id="head-to-head">Head-to-head</h3>',
                "<p>Read across a row for wins–losses against each opponent. Select a score to see the draws.</p>",
                '<div class="scroll" role="region" aria-label="All matchups" tabindex="0">',
                '<table class="matrix" aria-labelledby="head-to-head">',
                '<thead><tr><th scope="col">Strategy</th>'
                + "".join(f'<th scope="col">{p}</th>' for p in self.order)
                + "</tr></thead><tbody>",
            ]
        )
        for p in self.order:
            lines.append(f'<tr><th scope="row">{p}</th>')
            for other in self.order:
                if p == other:
                    lines.append('<td class="self">—</td>')
                    continue
                w, l, d = self.scores[p, other]
                kind = "win" if w > l else ("loss" if w < l else "tie")
                label = f"{p} vs {other} · {w} wins, {l} losses, {d:,} draws"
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
