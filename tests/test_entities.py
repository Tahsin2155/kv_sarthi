"""Class / subject / exam extraction used for conversation context."""
import pytest

from kvsarthi.entities import extract
from kvsarthi.state import MAX_STORED_TURNS, ChatState


@pytest.mark.parametrize("text, level", [
    ("what subjects are in class 10", "10"),
    ("class 9 timetable", "9"),
    ("10th std holidays", "10"),
    ("class x maths", "10"),
    ("class XII physics practical", "12"),
    ("11th chemistry", "11"),
    ("xi students", "11"),
])
def test_class_levels(text, level):
    assert extract(text)["class_level"] == level


def test_plain_x_and_numbers_are_not_a_class():
    assert "class_level" not in extract("x marks the spot")
    assert "class_level" not in extract("fine is rs 10 per day")


def test_computer_lab_is_not_the_computer_science_subject():
    assert "subject" not in extract("is there a computer lab?")
    assert extract("class 12 computer science")["subject"] == "computer science"
    assert extract("cs practical")["subject"] == "computer science"


def test_history_is_capped():
    s = ChatState()
    for i in range(MAX_STORED_TURNS + 25):
        s.add("user", str(i))
    assert len(s.history) == MAX_STORED_TURNS
    assert s.history[-1] == ("user", str(MAX_STORED_TURNS + 24))
