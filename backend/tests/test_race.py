from app.race import GAP_SECONDS, LEAD_SECONDS, QUESTION_SECONDS, Player, Question, RaceError, RaceStore


class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


def questions(n=3):
    return [Question(prompt=f"w{i}", options=["a", "b", "c", "d"], answer=i % 4) for i in range(n)]


def setup(n=3):
    clock = Clock()
    store = RaceStore(now=clock)
    host = Player(id="host", name="H", avatar="x")
    room = store.create(host, questions(n))
    store.join(room.code, Player(id="p2", name="P2", avatar="y"))
    return clock, store, room.code


def test_question_opens_after_lead_in_and_hides_answer():
    clock, store, code = setup()
    store.start(code, "host")
    view = store.state(code, "host")
    assert view["current"]["answer"] is None
    assert view["current"]["starts_in"] == LEAD_SECONDS


def test_answer_before_opening_is_rejected():
    clock, store, code = setup()
    store.start(code, "host")
    try:
        store.answer(code, "p2", 0, 0)
        assert False
    except RaceError as e:
        assert e.code == "closed"


def test_first_correct_answer_takes_the_point_and_reveals():
    clock, store, code = setup()
    store.start(code, "host")
    clock.t += LEAD_SECONDS
    assert store.answer(code, "p2", 0, 0)["correct"] is True  # q0 answer is index 0
    view = store.state(code, "host")
    assert view["current"]["phase"] == "gap"
    assert view["current"]["answer"] == 0
    assert view["winner"] == "p2"
    players = {p["id"]: p["score"] for p in view["players"]}
    assert players == {"p2": 1, "host": 0}


def test_second_player_is_too_late_after_the_point_is_taken():
    clock, store, code = setup()
    store.start(code, "host")
    clock.t += LEAD_SECONDS
    store.answer(code, "p2", 0, 0)
    try:
        store.answer(code, "host", 0, 0)
        assert False
    except RaceError as e:
        assert e.code == "closed"


def test_wrong_answer_locks_only_that_player_for_that_question():
    clock, store, code = setup()
    store.start(code, "host")
    clock.t += LEAD_SECONDS
    assert store.answer(code, "p2", 0, 3)["correct"] is False
    try:
        store.answer(code, "p2", 0, 0)
        assert False
    except RaceError as e:
        assert e.code == "already_answered"
    assert store.answer(code, "host", 0, 0)["correct"] is True  # host can still win


def test_timeout_closes_question_with_no_point_then_next_opens_after_gap():
    clock, store, code = setup()
    store.start(code, "host")
    clock.t += LEAD_SECONDS + QUESTION_SECONDS + 0.01
    view = store.state(code, "host")
    assert view["current"]["phase"] == "gap"
    assert view["winner"] is None
    clock.t += GAP_SECONDS
    view = store.state(code, "host")
    assert view["current"]["index"] == 1
    assert view["current"]["phase"] == "open"


def test_race_ends_after_last_question():
    clock, store, code = setup(n=2)
    store.start(code, "host")
    clock.t += LEAD_SECONDS
    store.answer(code, "host", 0, 0)
    clock.t += GAP_SECONDS
    store.answer(code, "host", 1, 1)
    # The last answer is revealed for one gap, then the race ends.
    assert store.state(code, "host")["status"] == "running"
    clock.t += GAP_SECONDS
    view = store.state(code, "host")
    assert view["status"] == "ended"
    assert view["current"] is None  # nothing left to answer
    assert view["players"][0]["score"] == 2


def test_only_host_starts_and_room_does_not_restart():
    clock, store, code = setup()
    try:
        store.start(code, "p2")
        assert False
    except RaceError as e:
        assert e.code == "forbidden"
    store.start(code, "host")
    try:
        store.start(code, "host")
        assert False
    except RaceError as e:
        assert e.code == "started"


def test_room_is_full_at_eight_players_and_codes_are_case_insensitive():
    clock, store, code = setup()
    for i in range(3, 9):
        store.join(code, Player(id=f"p{i}", name="x", avatar="y"))
    try:
        store.join(code, Player(id="p9", name="x", avatar="y"))
        assert False
    except RaceError as e:
        assert e.code == "full"
    assert store.state(code.lower(), "host")["code"] == code


def test_wrong_question_index_is_rejected():
    clock, store, code = setup()
    store.start(code, "host")
    clock.t += LEAD_SECONDS
    try:
        store.answer(code, "p2", 2, 0)
        assert False
    except RaceError as e:
        assert e.code == "wrong_question"
