"""Make a self-contained, local browser dashboard from the saved snapshot."""

from voltiq.ingest import CACHE, ROOT
from voltiq.snapshot import BUNDLE


def render():
    web = ROOT / "web"
    html = (web / "index.html").read_text(encoding="utf8")
    styles = (web / "style.css").read_text(encoding="utf8")
    script = (web / "app.js").read_text(encoding="utf8")
    data = BUNDLE.read_text(encoding="utf8").replace("<", "\\u003c")
    license_text = (ROOT / "LICENSE").read_text(encoding="utf8")
    html = html.replace("<head>", f"<head>\n<!--\n{license_text}\n-->")
    return html.replace(
        '<link rel="stylesheet" href="/assets/style.css" />', f"<style>{styles}</style>"
    ).replace(
        '<script src="/assets/app.js"></script>',
        f"<script>window.VOLT_DATA={data};</script><script>{script}</script>",
    )


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    (CACHE / "Volt-IQ.html").write_text(render(), encoding="utf8")
