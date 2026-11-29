"""Local conversational movie tester; model work stays in the API process."""

import html

import requests
import streamlit as st

from src.common.config import ROOT, APIConfig, load_config
from src.ui.client import call

CONFIG = load_config(ROOT / "configs/api.yaml", APIConfig)
POSTER_BASE = f"http://{CONFIG.host}:{CONFIG.poster_port}"

MODE_LABELS = {
    "content": "Content similarity",
    "similar": "Shared genres and IMDb rating",
    "company": "Verified production company",
    "preferences": "Your stated likes and dislikes",
    "popularity": "Popularity",
    "imdb_highest": "Highest IMDb rating",
    "imdb_lowest": "Lowest IMDb rating",
    "newest": "Newest first",
    "oldest": "Oldest first",
    "shortest": "Shortest first",
    "longest": "Longest first",
    "most_popular": "Most popular",
    "least_popular": "Least popular",
}

st.set_page_config(
    page_title="Film conversation",
    page_icon="🎞️",
    layout="centered",
    initial_sidebar_state="collapsed",
)
st.markdown(
    """<style>
:root { color-scheme: light; }
.stApp { background:#f7f4ec; color:#242a2e; }
.block-container { max-width:840px; padding-top:4rem; padding-bottom:5rem; }
[data-testid="stSidebar"],[data-testid="collapsedControl"] { display:none; }
h1,h2,h3 { font-family:Georgia,serif!important; color:#242a2e!important; }
h1 { font-weight:400!important; letter-spacing:-.045em; }
.eyebrow { color:#8c3d2b; font-size:.73rem; letter-spacing:.18em;
 text-transform:uppercase; font-weight:700; margin-bottom:.35rem; }
.intro { color:#5e665f; margin-top:-.5rem; margin-bottom:1.4rem; }
.welcome-space { height:clamp(6rem,24vh,16rem); }
.welcome { text-align:center; max-width:710px; margin:0 auto 1.6rem; }
.welcome h1 { font:400 clamp(2.8rem,5vw,4.25rem)/1.08 Georgia,serif;
 letter-spacing:-.05em; margin:.35rem 0 .8rem; }
.welcome p { color:#5e665f; font-size:1.02rem; margin:0; }
.ticket { display:flex; align-items:center; gap:1rem; padding:1rem 0;
 border-top:1px solid #d9d1c1; }
.ticket:last-child { border-bottom:1px solid #d9d1c1; }
.rank { min-width:2.6rem; color:#a95436; font:1.6rem Georgia,serif; }
.poster { width:68px; height:102px; flex:none; background:#eee8da; border-radius:5px;
 display:grid; place-items:center; color:#716c60; font-size:.7rem;
 text-align:center; overflow:hidden; }
.poster img { width:100%; height:100%; object-fit:cover; }
.film-info { min-width:0; }
.film-title { color:#242a2e; font-weight:700; font-size:1.02rem; }
.facts { color:#616960; font-size:.86rem; margin-top:.22rem; }
.mode { color:#876c4d; font-size:.78rem; letter-spacing:.04em; margin:.5rem 0 1rem; }
[data-testid="stChatMessage"] { background:#fffdf8; border:1px solid #e1d9c9; border-radius:12px; }
[data-testid="stChatInput"] textarea { background:#fffdf8; }
button[kind="primary"] { background:#8c3d2b; border-color:#8c3d2b; }
button:focus-visible,a:focus-visible,textarea:focus-visible {
 outline:3px solid #d29b45!important; outline-offset:2px; }
@media(max-width:640px) { .block-container { padding-top:3.5rem; }
 .welcome-space { height:clamp(4rem,15vh,7rem); }
 .ticket { gap:.6rem; } }
@media(prefers-reduced-motion:reduce) { * { transition:none!important; animation:none!important; } }
</style>""",
    unsafe_allow_html=True,
)


def reset_conversation():
    st.session_state.pop("chat_user", None)
    st.session_state.chat_state = {}
    st.session_state.chat_messages = []
    st.session_state.chat_movie_ids = []


def posters_available():
    try:
        response = requests.get(POSTER_BASE + "/health", timeout=0.5)
        return response.ok and response.json().get("ready") is True
    except (requests.RequestException, ValueError):
        return False


def movie_list(movies, *, show_posters=False):
    for rank, movie in enumerate(movies, 1):
        facts = [", ".join(movie["genres"])]
        if movie["year"] is not None:
            facts.append(str(movie["year"]))
        if movie["runtime_minutes"] is not None:
            mark = " · estimated" if movie.get("runtime_imputed") else ""
            facts.append(f"{movie['runtime_minutes']} min{mark}")
        if movie["imdb_rating"] is not None:
            facts.append(f"IMDb {movie['imdb_rating']:g}/10")
        poster = (
            f'<div class="poster"><img src="{POSTER_BASE}/poster/{int(movie["movie_id"])}" '
            f'alt="Poster for {html.escape(movie["title"], quote=True)}"></div>'
            if show_posters
            else '<div class="poster">Poster<br>unavailable</div>'
        )
        st.markdown(
            '<div class="ticket"><div class="rank">'
            + f"{rank:02}"
            + "</div>"
            + poster
            + '<div class="film-info"><div class="film-title">'
            + html.escape(movie["title"])
            + '</div><div class="facts">'
            + html.escape(" · ".join(f for f in facts if f))
            + "</div></div></div>",
            unsafe_allow_html=True,
        )


if "chat_user" in st.session_state or "chat_messages" not in st.session_state:
    reset_conversation()

show_posters = posters_available()
has_messages = bool(st.session_state.chat_messages)
toolbar_left, toolbar_reset, toolbar_about = st.columns([5, 2, 1])
with toolbar_reset:
    if has_messages and st.button("New conversation", use_container_width=True):
        reset_conversation()
        st.rerun()
with toolbar_about:
    if show_posters:
        with st.popover("About", use_container_width=True):
            st.markdown("**Film data and poster source**")
            st.image(str(ROOT / "assets/tmdb_logo.svg"), width=90)
            st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")
            st.markdown("[TMDB](https://www.themoviedb.org)")

if has_messages:
    st.markdown('<div class="eyebrow">Your film desk</div>', unsafe_allow_html=True)
    st.title("Find your next film")
else:
    st.markdown('<div class="welcome-space"></div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="welcome"><div class="eyebrow">Your film desk</div>'
        "<h1>Find your next film</h1><p>Tell me what you feel like watching.</p></div>",
        unsafe_allow_html=True,
    )

for message in st.session_state.chat_messages:
    with st.chat_message(message["role"]):
        st.write(message["text"])
        if message.get("movies"):
            label = html.escape(MODE_LABELS.get(message["mode"], message["mode"]))
            st.markdown(
                f'<div class="mode">{label} · {len(message["movies"])} suggestions</div>',
                unsafe_allow_html=True,
            )
            movie_list(message["movies"], show_posters=show_posters)
        for notice in message.get("notices", []):
            if "Rate a movie" not in notice:
                st.caption(notice)

if has_messages:
    prompt = st.chat_input("Ask for a film or change your request", key="film_prompt")
else:
    with st.container():
        prompt = st.chat_input("Tell me what you feel like watching", key="film_prompt")
if prompt:
    st.session_state.chat_messages.append({"role": "user", "text": prompt})
    try:
        with st.spinner("Reading your request and finding films locally…"):
            result = call(
                "POST",
                "/chat",
                data={
                    "message": prompt,
                    "state": st.session_state.chat_state,
                    "previous_movie_ids": st.session_state.chat_movie_ids,
                },
            )
        st.session_state.chat_state = result["state"]
        if result["movies"]:
            st.session_state.chat_movie_ids = [m["movie_id"] for m in result["movies"]]
        st.session_state.chat_messages.append(
            {
                "role": "assistant",
                "text": result["answer"],
                "movies": result["movies"],
                "notices": result["notices"],
                "mode": result["mode"],
            }
        )
    except RuntimeError as error:
        st.session_state.chat_messages.append({"role": "assistant", "text": str(error)})
    st.rerun()
