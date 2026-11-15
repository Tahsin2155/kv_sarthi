"""What the offline bot answers: retrieval, formatting, real school facts."""
from kvsarthi.bot import KVSarthi
from kvsarthi.state import ChatState

from tests.helpers import full_kb


def ask(bot, message):
    return bot.reply(message, ChatState()).text


def offline(kb=None):
    return KVSarthi(kb=kb, force_offline=True) if kb else KVSarthi(force_offline=True)


def test_missing_info_is_not_invented():
    assert "don't have" in ask(offline(), "when are the unit tests?").lower()


def test_unrelated_text_gets_not_sure():
    assert "not sure" in ask(offline(), "blah blah xyz").lower()


def test_out_of_scope_refused():
    assert "only help" in ask(offline(), "tell me a joke").lower()


def test_most_specific_fact_wins():
    bot = offline(full_kb())
    r = ask(bot, "is there a computer lab?")
    assert "Computer lab" in r and "Laboratories" not in r
    r = ask(bot, "when are the pre board exams?")
    assert "Pre-Board" in r and "CBSE" not in r


def test_retrieval_handles_typos_and_paraphrase():
    bot = offline()
    assert "14 days" in ask(bot, "how many days can i keep a library book")
    assert "Rs. 5" in ask(bot, "fine for late book return")
    assert "Library" in ask(bot, "libary timming")


def test_compound_question_answers_both_parts():
    r = ask(offline(), "when does school start and end")
    assert "School start time" in r and "School closing time" in r


def test_broad_topic_shows_menu_of_known_facts_only():
    r = ask(offline(), "exams")
    assert "Pre-Board exams" in r and "Re-evaluation" in r
    assert "Half-yearly" not in r            # still unknown, so not offered


def test_keyword_beats_wrong_classifier_section():
    bot = offline()
    s = ChatState()
    assert "7 December" in bot.reply("when is PB2", s).text
    assert "16 November" in bot.reply("and PB1?", s).text


def test_answers_have_line_breaks():
    bot = offline()
    lib = ask(bot, "tell me about the library")
    assert lib.startswith("**Library**\n\n- ") and lib.count("\n- ") >= 3
    assert "Rs. 5 per day" in lib             # "Rs. 5" is not split mid-sentence
    assert "\n\n- School timings\n- Subjects and streams" in ask(bot, "hello")
    assert "\n\n- Morning assembly\n- School start time" in ask(bot, "tell me the school timings")
    assert "\n\n**School closing time" in ask(bot, "when does school start and end")


def test_real_school_facts():
    bot = offline()
    expected = {
        "when is assembly?": "8:00 AM to 8:20 AM",
        "when is lunch break": "11:00 AM to 11:30 AM",
        "when is pre board 1?": "16 November",
        "is there a school bus?": "does not provide",
        "do you have commerce stream?": "Only the Science stream",
        "do you have a football ground": "cricket, volleyball and football",
        "is there ncc": "NCC has not been allotted",
        "do you have smart classrooms": "ten e-classrooms",
        "is there an atal tinkering lab": "does not have an Atal Tinkering Lab",
    }
    for question, fragment in expected.items():
        assert fragment in ask(bot, question), question


def test_contact_replies_pick_the_right_fields():
    bot = offline()
    r = ask(bot, "what is the school phone number")
    assert "03713-299928" in r and "Rinju Mani Kalita" in r
    assert "\n- **Phone:** 03713-299928" in r
    r = ask(bot, "what is the cbse school code")
    assert "39705" in r and "03713" not in r
    r = ask(bot, "tell me about the school")
    assert "2019" in r and "130 students" in r


def test_goodbye_and_thanks_get_different_replies():
    bot = offline()
    assert ask(bot, "bye").startswith("Bye!")
    assert ask(bot, "thank you").startswith("You're welcome")
