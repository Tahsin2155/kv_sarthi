import streamlit as st

from kvsarthi.bot import KVSarthi
from kvsarthi.config import model_name
from kvsarthi.state import ChatState

st.set_page_config(page_title="KV Sarthi", page_icon="🎓")


@st.cache_resource
def get_bot() -> KVSarthi:
    return KVSarthi()


bot = get_bot()
if "state" not in st.session_state:
    st.session_state.state = ChatState()
    st.session_state.messages = []

with st.sidebar:
    st.header("KV Sarthi")
    st.caption("Your guide to life at KV Dalgaon")
    force_offline = st.toggle("Force offline mode (demo)", value=False)
    show_debug = st.toggle("Show debug info", value=False)
    st.caption(f"Model: {model_name()}")
    st.caption("Gemini key: " + ("found" if bot.gemini.configured else "not set, running offline"))
    if st.button("New chat"):
        st.session_state.state = ChatState()
        st.session_state.messages = []
        st.rerun()

st.title("🎓 KV Sarthi")
st.caption("Ask about school timings, subjects, exams and facilities.")

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["text"])
        if show_debug and m.get("debug"):
            st.caption(m["debug"])

if prompt := st.chat_input("Ask KV Sarthi..."):
    st.session_state.messages.append({"role": "user", "text": prompt})
    with st.chat_message("user"):
        st.write(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            r = bot.reply(prompt, st.session_state.state, force_offline=force_offline)
        st.write(r.text)
        debug = f"mode={r.mode} | intent={r.intent} ({r.confidence:.2f})" + (f" | {r.note}" if r.note else "")
        if show_debug:
            st.caption(debug)
    st.session_state.messages.append({"role": "assistant", "text": r.text, "debug": debug})
