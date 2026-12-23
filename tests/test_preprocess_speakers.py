import json

from participation_certificate.preprocess_speakers import ProcessSpeakers


def _write(tmp_path, sessions, speakers):
    sessions_path = tmp_path / "sessions.json"
    speakers_path = tmp_path / "speakers.json"
    sessions_path.write_text(json.dumps(sessions), encoding="utf-8")
    speakers_path.write_text(json.dumps(speakers), encoding="utf-8")
    return sessions_path, speakers_path


SPEAKERS = [
    {"ID": "S1", "name": "Ada Böhm", "email": "ada@example.org"},
    {"ID": "S2", "name": "sethaxen", "email": "seth@example.org"},
    {"ID": "S3", "name": "No Mail", "email": ""},
]


def test_one_certificate_per_speaker_and_session(tmp_path):
    sessions = [
        {"ID": "T1", "title": "Talk A", "speaker_ids": ["S1", "S2"]},
        {"ID": "T2", "title": "Talk B", "speaker_ids": ["S1"]},
    ]
    attendees = ProcessSpeakers(*_write(tmp_path, sessions, SPEAKERS)).attendees
    assert [(a.speaker_id, a.proposal_id) for a in attendees] == [
        ("S1", "T1"),
        ("S2", "T1"),
        ("S1", "T2"),
    ]
    assert attendees[0].talk_title == "Talk A"
    assert attendees[0].email == "ada@example.org"
    assert len({a.uuid for a in attendees}) == len(attendees)


def test_name_is_kept_exactly_as_the_speaker_entered_it(tmp_path):
    sessions = [{"ID": "T1", "title": "Talk A", "speaker_ids": ["S2"]}]
    (attendee,) = ProcessSpeakers(*_write(tmp_path, sessions, SPEAKERS)).attendees
    assert attendee.full_name == "sethaxen"
    assert attendee.first_name == "sethaxen"


def test_unresolvable_speakers_and_incomplete_sessions_are_skipped(tmp_path):
    sessions = [
        {"ID": "T1", "title": "Talk A", "speaker_ids": ["S3", "UNKNOWN", "S1"]},
        {"ID": "T2", "title": "", "speaker_ids": ["S1"]},
        {"ID": "T3", "title": "Talk C", "speaker_ids": []},
    ]
    attendees = ProcessSpeakers(*_write(tmp_path, sessions, SPEAKERS)).attendees
    assert [(a.speaker_id, a.proposal_id) for a in attendees] == [("S1", "T1")]
