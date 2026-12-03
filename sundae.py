"""Draws the visitor's sundae as an SVG picture. No Streamlit in this file.

Each flavor with scoops gets a scoop of ice cream in its flavor color. The more scoops
the visitor gives a flavor, the bigger its scoop. A flavor with 0 scoops is left out.
"""
from scoring import FLAVORS

WIDTH, HEIGHT = 240, 290

# Where each flavor's scoop sits (center x, center y): three on the bottom row, two on top.
SLOTS = {
    "Mint Chip": (62, 158), "Strawberry": (120, 158), "Chocolate": (178, 158),
    "Pistachio": (91, 108), "Vanilla": (149, 108),
}
GLASS = "#8A6A66"


def scoop_radius(n: int) -> float:
    """Radius in picture units: 0 scoops is not drawn, 10 scoops is the biggest."""
    return 10 + 2.8 * n


def sundae_svg(scoops: dict) -> str:
    """Return the sundae as an SVG string. scoops: flavor name -> number of scoops (0 to 10)."""
    drawn = [(f, scoops.get(f["flavor"], 0)) for f in FLAVORS if scoops.get(f["flavor"], 0) > 0]
    parts = [f'<svg viewBox="0 0 {WIDTH} {HEIGHT}" xmlns="http://www.w3.org/2000/svg" '
             f'role="img" aria-label="Your sundae, with a scoop for each flavor you gave scoops to" '
             f'width="{WIDTH}" height="{HEIGHT}">',
             '<style>@keyframes pop{0%{transform:scale(.85)}60%{transform:scale(1.06)}100%{transform:scale(1)}}'
             '.scoop{animation:pop .35s ease-out;transform-box:fill-box;transform-origin:center}</style>']

    # the glass: stem and foot first, then the bowl in front of the bottom scoops
    parts.append(f'<ellipse cx="120" cy="276" rx="48" ry="8" fill="#FCE4EC" stroke="{GLASS}" stroke-width="2"/>')
    parts.append(f'<rect x="113" y="222" width="14" height="52" rx="4" fill="#FCE4EC" stroke="{GLASS}" stroke-width="2"/>')

    # top row first, so the bottom row sits in front of it
    for f, n in sorted(drawn, key=lambda item: SLOTS[item[0]["flavor"]][1]):
        cx, cy = SLOTS[f["flavor"]]
        r = scoop_radius(n)
        parts.append(f'<g class="scoop"><circle cx="{cx}" cy="{cy}" r="{r:.1f}" fill="{f["color"]}" '
                     f'stroke="{GLASS}" stroke-width="1.5"><title>{f["flavor"]}: {n} scoops</title></circle>'
                     f'<ellipse cx="{cx - r * 0.35:.1f}" cy="{cy - r * 0.4:.1f}" rx="{r * 0.22:.1f}" '
                     f'ry="{r * 0.13:.1f}" fill="#FFFFFF" opacity="0.55"/></g>')

    # the bowl of the glass, see-through so the scoops show inside it
    parts.append(f'<path d="M 28 162 Q 30 230 120 232 Q 210 230 212 162 Z" fill="#FFFFFF" fill-opacity="0.55" '
                 f'stroke="{GLASS}" stroke-width="2"/>')
    parts.append(f'<path d="M 28 162 L 212 162" stroke="{GLASS}" stroke-width="2"/>')

    # a cherry on top, once there is something to put it on
    if drawn:
        top = min(SLOTS[f["flavor"]][1] - scoop_radius(n) for f, n in drawn)
        cherry_y = top - 6
        parts.append(f'<path d="M 120 {cherry_y:.1f} Q 126 {cherry_y - 14:.1f} 134 {cherry_y - 20:.1f}" '
                     f'stroke="#4F7A3A" stroke-width="2.5" fill="none"/>')
        parts.append(f'<circle cx="120" cy="{cherry_y:.1f}" r="8" fill="#C8102E" stroke="{GLASS}" stroke-width="1.5"/>')
    else:
        parts.append(f'<text x="120" y="120" text-anchor="middle" font-size="14" fill="{GLASS}">'
                     f'Your glass is empty.</text>')
        parts.append(f'<text x="120" y="140" text-anchor="middle" font-size="14" fill="{GLASS}">'
                     f'Add some scoops!</text>')
    parts.append("</svg>")
    return "".join(parts)
