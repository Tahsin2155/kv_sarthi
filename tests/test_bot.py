"""Online/offline switching, conversation context and input handling."""
from kvsarthi.bot import KVSarthi
from kvsarthi.gemini_client import GeminiClient
from kvsarthi.state import ChatState

from tests.helpers import FakeGemini, full_kb, kb_with_lunch_and_closing


def test_online_sends_whole_knowledge_base():
    g = FakeGemini("lunch is at 12:30")
    bot = KVSarthi(kb=kb_with_lunch_and_closing(), gemini=g)
    r = bot.reply("when is lunch?", ChatState())
    assert r.mode == "online" and r.text == "lunch is at 12:30"
    assert "Lunch break: 12:30 to 1:00 PM" in g.calls[0][2]      # facts from every section
    assert "Library" in g.calls[0][2]                            # not just the timings section


def test_gemini_failure_falls_back_to_offline():
    bot = KVSarthi(kb=kb_with_lunch_and_closing(), gemini=FakeGemini(fail=True))
    r = bot.reply("when is lunch break?", ChatState())
    assert r.mode == "offline" and "12:30 to 1:00 PM" in r.text
    assert "simulated outage" in r.note


def test_no_api_key_means_offline():
    bot = KVSarthi(kb=kb_with_lunch_and_closing(), gemini=GeminiClient(api_key=""))
    r = bot.reply("hello", ChatState())
    assert r.mode == "offline" and "no API key" in r.note


def test_force_offline_is_per_call():
    bot = KVSarthi(kb=kb_with_lunch_and_closing(), gemini=FakeGemini("hello from gemini"))
    assert bot.reply("hi", ChatState(), force_offline=True).mode == "offline"
    assert bot.reply("hi", ChatState()).mode == "online"


def test_empty_and_long_input():
    g = FakeGemini("ok")
    bot = KVSarthi(kb=kb_with_lunch_and_closing(), gemini=g)
    assert bot.reply("   ", ChatState()).text == "Please type a question."
    assert not g.calls
    bot.reply("x" * 5000, ChatState())
    assert len(g.calls[0][0]) == 500


def test_offline_followup_keeps_context():
    bot = KVSarthi(kb=kb_with_lunch_and_closing(), force_offline=True)
    s = ChatState()
    bot.reply("when is lunch break?", s)
    assert "2:30 PM" in bot.reply("and closing?", s).text


def test_context_carries_from_online_to_offline():
    g = FakeGemini("ok")
    bot = KVSarthi(kb=kb_with_lunch_and_closing(), gemini=g)
    s = ChatState()
    bot.reply("when is lunch break?", s)      # online turn
    g.fail = True                              # connection drops
    r = bot.reply("and closing?", s)
    assert r.mode == "offline" and "2:30 PM" in r.text


def test_state_tracks_entities():
    bot = KVSarthi(kb=kb_with_lunch_and_closing(), force_offline=True)
    s = ChatState()
    bot.reply("when is the class 12 physics practical?", s)
    assert s.class_level == "12" and s.subject == "physics"
    assert "class 12" in s.summary()


def test_short_followup_stays_on_topic():
    bot = KVSarthi(kb=full_kb(), force_offline=True)
    s = ChatState()
    bot.reply("when do the boards start", s)
    assert "Practical" in bot.reply("and practicals?", s).text
    assert "Marking" in bot.reply("what about the marking scheme?", s).text
