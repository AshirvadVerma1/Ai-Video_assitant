"""All custom CSS for the Streamlit app."""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Public+Sans:wght@400;500;600&display=swap');

:root {
  --paper: #F4F5F7;  --ink: #12151C;  --muted: #5B6270;  --line: #DCDFE6;
  --accent: #2B50FF; --mark: #FFE35C; --card: #FFFFFF;
}

/* ── base type ── */
.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea,
.stApp button, .stApp [data-baseweb="select"] { font-family: 'Public Sans', system-ui, sans-serif; }
h1, h2, h3, h4, .brand, .title, .hero h1, button[data-baseweb="tab"] {
  font-family: 'Bricolage Grotesque', 'Public Sans', sans-serif !important;
  letter-spacing: -0.02em;
}
.stApp { background: var(--paper); }
[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { max-width: 1080px; padding-top: 2.4rem; padding-bottom: 4rem; }

/* ── sidebar ── */
[data-testid="stSidebar"] { border-right: 1px solid var(--line); }
.brand { font-size: 1.45rem; font-weight: 800; line-height: 1.05; margin: .2rem 0 .2rem; }
.brand-sub { color: var(--muted); font-size: .85rem; margin-bottom: 1.2rem; }

/* ── landing ── */
.hero { padding: 2.2rem 0 1.8rem; }
.hero h1 { font-size: clamp(2.5rem, 6vw, 4.4rem); line-height: 1.0; font-weight: 800;
           margin: 0 0 1.1rem; letter-spacing: -0.035em; }
.hero p { max-width: 48ch; color: var(--muted); font-size: 1.08rem; line-height: 1.65; margin: 0; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 14px; }

/* ── results header ── */
.title { font-size: clamp(1.8rem, 3.6vw, 2.8rem); font-weight: 800; line-height: 1.08;
         letter-spacing: -0.03em; margin: 0 0 .9rem; }
.meta { display: flex; flex-wrap: wrap; gap: .4rem 2.2rem; margin: 0 0 1.4rem; }
.meta div { display: flex; align-items: baseline; gap: .35rem; }
.meta b { font-family: 'Bricolage Grotesque', sans-serif; font-size: 1.3rem; font-weight: 700; }
.meta span { color: var(--muted); font-size: .85rem; }

button[data-baseweb="tab"] { font-weight: 600; font-size: 1rem; }

.lede { font-size: 1.25rem; line-height: 1.55; max-width: 62ch; margin: .6rem 0 1.4rem; }
.pill { display: inline-block; border: 1px solid var(--line); background: var(--card);
        border-radius: 999px; padding: .2rem .75rem; font-size: .82rem; margin: 0 .4rem .4rem 0; }

/* ── action items ── */
.todo { display: grid; grid-template-columns: 1fr auto; gap: 1.2rem; padding: .95rem 0;
        border-bottom: 1px solid var(--line); }
.todo:first-child { padding-top: .2rem; }
.todo .task { font-weight: 500; line-height: 1.65; }
.todo .task span { background: linear-gradient(transparent 58%, var(--mark) 58%);
                   -webkit-box-decoration-break: clone; box-decoration-break: clone; padding: 0 .1em; }
.todo .who { text-align: right; color: var(--muted); font-size: .85rem; line-height: 1.55; min-width: 9rem; }
.todo .who b { color: var(--ink); font-weight: 600; }
@media (max-width: 640px) {
  .todo { grid-template-columns: 1fr; gap: .2rem; }
  .todo .who { text-align: left; }
}

.empty { color: var(--muted); padding: 1.2rem 0; }

/* ── transcript ── */
.transcript { max-height: 540px; overflow: auto; background: var(--card); border: 1px solid var(--line);
              border-radius: 12px; padding: 1.3rem 1.5rem; }
.transcript p { max-width: 72ch; line-height: 1.75; margin: 0 0 1.05rem; }
mark { background: var(--mark); padding: 0 .12em; border-radius: 2px; }

/* ── chat ── */
.chat-empty { color: var(--muted); margin: .4rem 0 1rem; }
</style>
"""
