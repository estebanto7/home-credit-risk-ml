"""Project plot theme. Import once at the top of a notebook."""

import plotly.graph_objects as go
import plotly.io as pio

TEXT, BACKGROUND, GRID = "#2A4163", "#F2F2F2", "#FFFFFF"
# Navy is the general (or repaid) colour; orange is reserved for payment difficulties.
MAIN, DEFAULT_RISK, MUTED = TEXT, "#D9772B", "#8A9BB8"


def apply_theme(width=1100, height=500):
    """Activate the project theme and render figures as static PNG images."""
    axis = dict(linecolor=TEXT, zeroline=False, gridcolor=GRID)
    pio.templates["project"] = go.layout.Template(
        layout=dict(
            colorway=[MAIN, MUTED],
            paper_bgcolor=BACKGROUND,
            plot_bgcolor=BACKGROUND,
            font=dict(family="Arial, sans-serif", size=14, color=TEXT),
            title=dict(x=0.02, xanchor="left", font=dict(size=20)),
            margin=dict(l=80, r=40, t=80, b=70),
            xaxis={**axis, "showgrid": False},
            yaxis=axis,
        )
    )
    pio.templates.default = "project"
    pio.renderers.default = "png"
    pio.renderers["png"].width = width
    pio.renderers["png"].height = height
