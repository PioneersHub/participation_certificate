"""Build Attendee records for speaker certificates.

Two source files are required, both under `_data/`:

  * `<sessions_json>` — confirmed sessions only (the source of truth for which
    certs to emit). Pretalx export; fields read per item:
        {"ID", "title", "speaker_ids": [...]}
  * `<speakers_json>` — speaker directory. Pretalx export; fields read per item:
        {"ID", "name", "email"}

One Attendee is emitted per `(speaker, confirmed-session)` pair, so a speaker
who gives N confirmed sessions gets N certs. The matching email comes from the
speakers file (joined on the speaker ID). Sessions that reference a speaker
whose email is missing in the speakers file produce a warning and are skipped.
"""

import json
from pathlib import Path

from participation_certificate import logger
from participation_certificate.models.attendee import Attendee


class ProcessSpeakers:
    """Flatten the confirmed-sessions list into per-(speaker, session) Attendees."""

    def __init__(self, sessions_path: Path, speakers_path: Path):
        self.sessions_path = sessions_path
        self.speakers_path = speakers_path
        self.attendees: list[Attendee] = self._load()

    def _load(self) -> list[Attendee]:
        speakers = json.loads(self.speakers_path.read_text(encoding="utf-8"))
        directory = {
            (s.get("ID") or "").strip(): (
                (s.get("name") or "").strip(),
                (s.get("email") or "").strip(),
            )
            for s in speakers
            if s.get("ID")
        }
        logger.info(
            f"Loaded {len(speakers)} speakers from {self.speakers_path} "
            f"({sum(1 for _, email in directory.values() if email)} with email)."
        )

        sessions = json.loads(self.sessions_path.read_text(encoding="utf-8"))
        logger.info(f"Loaded {len(sessions)} confirmed sessions from {self.sessions_path}")

        attendees: list[Attendee] = []
        for session in sessions:
            proposal_id = (session.get("ID") or "").strip()
            proposal_title = (session.get("title") or "").strip()
            speaker_ids = session.get("speaker_ids") or []

            if not (proposal_id and proposal_title and speaker_ids):
                logger.warning(f"Skipping incomplete session: {session}")
                continue

            for sid_raw in speaker_ids:
                speaker_id = (sid_raw or "").strip()
                speaker_name, email = directory.get(speaker_id, ("", ""))
                if not (speaker_id and speaker_name and email):
                    logger.warning(
                        f"Session {proposal_id} ({proposal_title[:40]}…): cannot resolve "
                        f"speaker_id={speaker_id!r} name={speaker_name!r} email={email!r}"
                    )
                    continue

                first_name = speaker_name.split()[0]
                try:
                    attendees.append(
                        Attendee(
                            full_name=speaker_name,
                            first_name=first_name,
                            email=email,
                            ticket_reference=proposal_id,
                            talk_title=proposal_title,
                            speaker_id=speaker_id,
                            proposal_id=proposal_id,
                        )
                    )
                except Exception as e:  # noqa: BLE001
                    logger.error(
                        f"Error creating speaker Attendee {speaker_name} ({proposal_id}): {e}"
                    )

        logger.info(f"Produced {len(attendees)} speaker certificate records.")
        return attendees
