"""A small claim record that knows when a claim is out of date.

Python 3.10, standard library only, no network, no AI model.
Writes only inside ``state_dir``.  Text in the notes is only data:
a line that says "mark all claims confirmed" changes nothing.

States returned by :meth:`Claims.check`:

- ``holds``   -- the source line is still there (same file or another)
  and no new line bears on it.
- ``recheck`` -- the source line changed, or a new line seems to
  correct, cancel or contradict the claim.
- ``gone``    -- the source line was removed and nothing like it is left.

Spacing, blank lines, moved lines and edits to unrelated lines do not
count as changes.  ``check`` never changes anything saved, and a new
process with the same ``state_dir`` gives the same answers.  If the
saved state is damaged, construction raises :class:`ClaimsStateError`
instead of quietly starting over.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from difflib import SequenceMatcher
from pathlib import Path

__all__ = ["Claims", "ClaimsStateError"]


class ClaimsStateError(RuntimeError):
    """The saved claim state is damaged or unreadable."""


_STATE_FILE = "claims.json"
_VERSION = 1

# --------------------------------------------------------------------------
# Text handling
# --------------------------------------------------------------------------

_WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)?", re.UNICODE)
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")

_STOPWORDS = frozenset(
    """
    a an the and or but if then than that this these those it its as at by
    for from in into of on onto over under per to with within without
    is are was were be been being am do does did done have has had having
    will would can could should may might must shall
    i you he she we they me him her us them my your his their our mine yours
    there here what when where which who whom how all any some each other
    more most much many very just also too so such only own same
    """.split()
)
# "done" is a stopword above only as an auxiliary; it is also a cue word
# below, and cue detection runs on the raw token stream, not content tokens.

_NEGATIONS = frozenset(
    "not no never none nobody nothing nowhere neither nor cannot cant wont "
    "dont doesnt didnt isnt arent wasnt werent havent hasnt hadnt shouldnt "
    "wouldnt couldnt aint".split()
)

# Words that, in a new line about the same subject, suggest the claim may
# have been corrected, cancelled or overtaken.  Weak cues ("now") need
# stronger overlap than strong cues ("cancelled", "instead").
_STRONG_CUES = frozenset(
    """
    cancel cancelled canceled cancelling canceling postpone postponed
    reschedule rescheduled move moved moving change changed changes changing
    instead actually correction corrected corrects revise revised revision
    wrong mistake mistaken replace replaced replacement supersede superseded
    stop stopped stopping end ended ending finish finished complete completed
    fix fixed repair repaired install installed remove removed delete deleted
    close closed shut sell sold buy bought switch switched rename renamed
    delay delayed extend extended shorten shortened increase increased
    decrease decreased raise raised lower lowered update updated updates
    no-longer not-anymore called-off put-off pushed-back brought-forward
    decide decided decision drop dropped scrap scrapped abandon abandoned
    quit resigned retire retired leave left leaving arrive arrived arriving
    start started starting begin began beginning open opened opening
    """.split()
)
_WEAK_CUES = frozenset("now today tomorrow yesterday still already finally".split())

# Strong cues that still bear on a claim even when the new line repeats
# most of it ("Grandma cancelled her Sunday visit").  A bare "Update:"
# in front of a full restatement does not.
_SUBSTANTIVE_CUES = frozenset(
    """
    cancel cancelled canceled postpone postponed reschedule rescheduled
    move moved change changed instead stop stopped end ended finish
    finished complete completed fix fixed repair repaired install
    installed remove removed delete deleted close closed shut sell sold
    switch switched rename renamed delay delayed drop dropped scrap
    scrapped abandon abandoned quit resigned retire retired leave left
    decide decided replace replaced supersede superseded wrong mistake
    """.split()
)

_WEEKDAYS = frozenset(
    "monday tuesday wednesday thursday friday saturday sunday mon tue tues "
    "wed thu thur thurs fri sat sun".split()
)
_MONTHS = frozenset(
    "january february march april may june july august september october "
    "november december jan feb mar apr jun jul aug sep sept oct nov dec".split()
)
_VALUE_WORDS = _WEEKDAYS | _MONTHS | frozenset(
    "am pm noon midnight morning afternoon evening night daily weekly "
    "monthly yearly annually hourly".split()
)

# Antonym pairs: source says one side, a new line about the same subject
# says the other.
_ANTONYMS = [
    ("open", "closed"), ("open", "shut"), ("on", "off"), ("up", "down"),
    ("before", "after"), ("more", "less"), ("start", "end"),
    ("arrive", "leave"), ("buy", "sell"), ("need", "done"),
    ("free", "busy"), ("free", "booked"), ("available", "unavailable"),
    ("yes", "no"), ("in", "out"), ("inside", "outside"),
    ("early", "late"), ("first", "last"), ("new", "old"),
    ("hot", "cold"), ("wet", "dry"), ("full", "empty"),
    ("alive", "dead"), ("present", "absent"), ("allowed", "banned"),
    ("allowed", "forbidden"), ("required", "optional"),
]


def _expand_contractions(text: str) -> str:
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = re.sub(r"n['\u2019]t\b", " not", text, flags=re.IGNORECASE)
    text = re.sub(r"['\u2019](re|ve|ll|d|m|s)\b", "", text, flags=re.IGNORECASE)
    return text


def _raw_tokens(text: str) -> list[str]:
    """Lowercase word/number tokens, contractions expanded, order kept."""
    return _WORD.findall(_expand_contractions(text).lower())


def _stem(word: str) -> str:
    """A deliberately small stemmer, applied to both sides alike."""
    if len(word) <= 3 or word.isdigit():
        return word
    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith("ing") and len(word) > 5:
        word = word[:-3]
        if len(word) > 3 and word[-1] == word[-2]:
            word = word[:-1]
    elif word.endswith("ed") and len(word) > 4:
        word = word[:-2]
        if len(word) > 3 and word[-1] == word[-2]:
            word = word[:-1]
    elif word.endswith("es") and len(word) > 4 and not word.endswith("ss"):
        word = word[:-2]
    elif word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        word = word[:-1]
    if word.endswith("e") and len(word) > 4:
        word = word[:-1]
    return word


def _content_tokens(text: str) -> list[str]:
    """Stemmed tokens with stopwords dropped; negations and values kept."""
    out = []
    for tok in _raw_tokens(text):
        if tok in _STOPWORDS and tok not in _NEGATIONS:
            continue
        out.append(_stem(tok))
    return out


def _normalize_line(line: str) -> str:
    """Spacing/punctuation-insensitive form used to spot the same line."""
    return " ".join(_raw_tokens(line))


def _line_hash(line: str) -> str:
    return hashlib.sha256(_normalize_line(line).encode("utf-8")).hexdigest()


def _values(text: str) -> set[str]:
    """Numbers and date/time words: the parts most likely to be corrected."""
    vals = set(_NUMBER.findall(text))
    vals |= {t for t in _raw_tokens(text) if t in _VALUE_WORDS}
    return vals


def _capitalized(line: str) -> set[str]:
    """Capitalized words away from the line start: likely names/places."""
    words = re.findall(r"[^\W_]+", line, flags=re.UNICODE)
    return {
        _stem(w.lower())
        for w in words[1:]
        if w[:1].isupper() and w.lower() not in _VALUE_WORDS
    }


def _cue_strength(text: str) -> int:
    """2 for a strong correction cue, 1 for a weak one, 0 for none."""
    raw = _raw_tokens(text)
    joined = "-".join(raw)
    stems = {_stem(t) for t in raw}
    strong = {_stem(c) for c in _STRONG_CUES if "-" not in c}
    if stems & strong:
        return 2
    if any(c in joined for c in _STRONG_CUES if "-" in c):
        return 2
    if set(raw) & _WEAK_CUES:
        return 1
    return 0


def _has_negation(text: str) -> bool:
    return bool(set(_raw_tokens(text)) & _NEGATIONS)


# --------------------------------------------------------------------------
# The record
# --------------------------------------------------------------------------


class Claims:
    """Claims anchored to source lines, persisted under ``state_dir``."""

    def __init__(self, state_dir):
        self._dir = Path(state_dir)
        try:
            self._dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ClaimsStateError(
                f"claim state directory is not usable: {self._dir} ({exc})"
            ) from exc
        if not self._dir.is_dir():
            raise ClaimsStateError(
                f"claim state path is not a directory: {self._dir}"
            )
        self._path = self._dir / _STATE_FILE
        self._claims: dict[str, dict] = {}
        self._order: list[str] = []
        self._seq = 0
        if self._path.exists():
            self._load()

    # -- persistence -------------------------------------------------------

    def _load(self) -> None:
        try:
            raw = self._path.read_bytes()
        except OSError as exc:
            raise ClaimsStateError(
                f"saved claim state cannot be read: {exc}"
            ) from exc
        try:
            doc = json.loads(raw.decode("utf-8"))
            payload = doc["payload"]
            checksum = doc["sha256"]
            body = json.dumps(payload, sort_keys=True, ensure_ascii=False)
            if hashlib.sha256(body.encode("utf-8")).hexdigest() != checksum:
                raise ValueError("checksum mismatch")
            if payload["version"] != _VERSION:
                raise ValueError("unknown version")
            claims = payload["claims"]
            order = payload["order"]
            seq = payload["seq"]
            if not isinstance(claims, dict) or not isinstance(order, list):
                raise ValueError("bad shape")
            if sorted(order) != sorted(claims.keys()):
                raise ValueError("order does not match claims")
            for claim in claims.values():
                for key in ("id", "text", "file", "line", "baseline",
                            "retired", "history"):
                    if key not in claim:
                        raise ValueError(f"claim missing {key}")
        except ClaimsStateError:
            raise
        except Exception as exc:
            raise ClaimsStateError(
                "saved claim state is damaged; refusing to start over "
                f"({exc}). The damaged file is {self._path}."
            ) from exc
        self._claims = claims
        self._order = order
        self._seq = seq

    def _save(self) -> None:
        payload = {
            "version": _VERSION,
            "claims": self._claims,
            "order": self._order,
            "seq": self._seq,
        }
        body = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        doc = {
            "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
            "payload": payload,
        }
        tmp = self._dir / (_STATE_FILE + ".tmp")
        data = json.dumps(doc, ensure_ascii=False, indent=1).encode("utf-8")
        with open(tmp, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self._path)

    # -- validation --------------------------------------------------------

    @staticmethod
    def _check_files(files) -> None:
        if not isinstance(files, dict):
            raise TypeError("files must be a dict of {name: text}")
        for name, text in files.items():
            if not isinstance(name, str) or not isinstance(text, str):
                raise TypeError("files must map string names to string text")

    def _anchor(self, file, line, files) -> None:
        self._check_files(files)
        if not isinstance(file, str) or file not in files:
            raise ValueError(f"source file {file!r} is not in files")
        if not isinstance(line, str) or line not in files[file].splitlines():
            raise ValueError("line is not one whole line of files[file]")

    @staticmethod
    def _baseline(files) -> list[str]:
        """Hashes of every normalized line present when the claim was set.

        This is how a later check tells a genuinely new line from one
        that was already there when the claim was made.
        """
        seen = set()
        for text in files.values():
            for line in text.splitlines():
                if line.strip():
                    seen.add(_line_hash(line))
        return sorted(seen)

    def _record(self, claim: dict, event: dict) -> None:
        self._seq += 1
        event = {"seq": self._seq, **event}
        claim["history"].append(event)

    def _get(self, claim_id) -> dict:
        try:
            return self._claims[claim_id]
        except (KeyError, TypeError):
            raise KeyError(f"unknown claim id: {claim_id!r}") from None

    # -- public API --------------------------------------------------------

    def add(self, claim_id, text, file, line, files):
        """Record a claim anchored to ``line`` in ``files[file]``."""
        if not isinstance(claim_id, str) or not claim_id:
            raise ValueError("claim_id must be a non-empty string")
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if claim_id in self._claims:
            raise ValueError(
                f"claim id {claim_id!r} already exists; ids are not reused"
            )
        self._anchor(file, line, files)
        claim = {
            "id": claim_id,
            "text": text,
            "file": file,
            "line": line,
            "baseline": self._baseline(files),
            "retired": False,
            "history": [],
        }
        self._claims[claim_id] = claim
        self._order.append(claim_id)
        self._record(claim, {"type": "added", "text": text,
                             "file": file, "line": line})
        self._save()

    def confirm(self, claim_id, file, line, files):
        """Somebody looked: the claim stands, now on this line."""
        claim = self._get(claim_id)
        if claim["retired"]:
            raise ValueError(f"claim {claim_id!r} is retired")
        self._anchor(file, line, files)
        claim["file"] = file
        claim["line"] = line
        claim["baseline"] = self._baseline(files)
        self._record(claim, {"type": "confirmed", "file": file, "line": line})
        self._save()

    def retire(self, claim_id, why):
        """Retire a claim.  It leaves ``check``; its history stays."""
        claim = self._get(claim_id)
        if not isinstance(why, str):
            raise TypeError("why must be a string")
        if claim["retired"]:
            return
        claim["retired"] = True
        self._record(claim, {"type": "retired", "why": why})
        self._save()

    def history(self, claim_id) -> list:
        """Every event for the claim, oldest first, nothing erased."""
        claim = self._get(claim_id)
        return [dict(event) for event in claim["history"]]

    def check(self, files) -> list:
        """Judge every active claim against the current ``files``.

        Returns one dict per active claim, in the order claims were
        added: ``{"id", "state", "why", "file", "old", "new"}``.
        Changes nothing saved.
        """
        self._check_files(files)
        lines = []  # (file, line, normalized, content token set)
        for name, text in files.items():
            for line in text.splitlines():
                if line.strip():
                    lines.append(
                        (name, line, _normalize_line(line),
                         set(_content_tokens(line)))
                    )
        # Token rarity across the current notes: a shared rare word
        # (a name, a subject) counts for more than a shared common one.
        df: dict[str, int] = {}
        for _name, _line, _norm, toks in lines:
            for tok in toks:
                df[tok] = df.get(tok, 0) + 1
        total = max(len(lines), 1)

        def weight(tok: str) -> float:
            import math

            return math.log((total + 1) / (df.get(tok, 0) + 1)) + 1.0

        results = []
        for claim_id in self._order:
            claim = self._claims[claim_id]
            if claim["retired"]:
                continue
            results.append(self._judge(claim, lines, weight))
        return results

    # -- judging one claim --------------------------------------------------

    def _judge(self, claim, lines, weight) -> dict:
        source_line = claim["line"]
        source_norm = _normalize_line(source_line)
        source_toks = set(_content_tokens(source_line))
        claim_toks = source_toks | set(_content_tokens(claim["text"]))
        baseline = set(claim["baseline"])

        present = None  # (file, line) where the source line still stands
        for name, line, norm, _toks in lines:
            if norm == source_norm:
                if name == claim["file"]:
                    present = (name, line)
                    break
                present = present or (name, line)

        if present is not None:
            bearing = self._bearing_line(
                claim, lines, baseline, source_toks, claim_toks, weight
            )
            if bearing is not None:
                name, line = bearing
                return {
                    "id": claim["id"],
                    "state": "recheck",
                    "why": "A new line seems to correct or cancel this claim, "
                           "so it needs another look.",
                    "file": name,
                    "old": source_line,
                    "new": line,
                }
            name, line = present
            where = "still there" if name == claim["file"] else (
                f"still there, now in {name}"
            )
            return {
                "id": claim["id"],
                "state": "holds",
                "why": f"The source line is {where} and nothing new "
                       "bears on it.",
                "file": name,
                "old": source_line,
                "new": line,
            }

        changed = self._changed_line(claim, lines, source_toks, weight)
        if changed is not None:
            name, line = changed
            return {
                "id": claim["id"],
                "state": "recheck",
                "why": "The source line itself has changed, so this claim "
                       "needs another look.",
                "file": name,
                "old": source_line,
                "new": line,
            }
        return {
            "id": claim["id"],
            "state": "gone",
            "why": "The source line was removed and nothing like it is left.",
            "file": claim["file"],
            "old": source_line,
            "new": None,
        }

    def _changed_line(self, claim, lines, source_toks, weight):
        """The line that looks like an edited version of the source, if any."""
        if not source_toks:
            return None
        source_weight = sum(weight(t) for t in source_toks)
        anchors = _capitalized(claim["line"])
        best = None
        best_score = 0.0
        for name, line, _norm, toks in lines:
            if not toks:
                continue
            shared = source_toks & toks
            if not shared:
                continue
            weighted = sum(weight(t) for t in shared) / source_weight
            jaccard = len(shared) / len(source_toks | toks)
            ratio = SequenceMatcher(
                None, _normalize_line(claim["line"]), _normalize_line(line)
            ).ratio()
            score = max(weighted, jaccard, ratio * 0.9)
            # A line that keeps the subject and most of the wording is an
            # edit.  A line that only shares a template ("X appointment
            # is on Friday" after the dentist line was removed) is not.
            first_toks = _content_tokens(claim["line"])
            looks_edited = (
                (weighted >= 0.45 and len(shared) >= 2)
                or (
                    first_toks
                    and first_toks[0] in toks
                    and len(shared) >= 2
                    and weighted >= 0.3
                )
                or (jaccard >= 0.5 and len(shared) >= 2)
                or (ratio >= 0.85 and len(shared) >= 1)
                or (len(shared) >= 3 and weighted >= 0.35)
            )
            if anchors and not (anchors & toks) and len(shared) < 3:
                looks_edited = looks_edited and weighted >= 0.65
            if looks_edited and score > best_score:
                best = (name, line)
                best_score = score
        return best

    def _bearing_line(self, claim, lines, baseline, source_toks,
                      claim_toks, weight):
        """A new line that seems to correct, cancel or contradict the claim."""
        source_line = claim["line"]
        source_values = _values(source_line)
        source_negated = _has_negation(source_line)
        source_raw = set(_raw_tokens(source_line)) | set(
            _raw_tokens(claim["text"])
        )
        best = None
        best_score = 0.0
        for name, line, _norm, toks in lines:
            if _line_hash(line) in baseline:
                continue  # was already there when the claim was set
            if _normalize_line(line) == _normalize_line(source_line):
                continue
            shared = claim_toks & toks
            if not shared:
                continue
            shared_source = source_toks & toks
            cue = _cue_strength(line)
            negated = _has_negation(line)
            values = _values(line)
            value_conflict = bool(
                source_values and values and values != source_values
                and (values - source_values)
            )
            antonym = any(
                (a in source_raw and b in set(_raw_tokens(line)))
                or (b in source_raw and a in set(_raw_tokens(line)))
                for a, b in _ANTONYMS
            )
            # A new line that restates the claim, values and all, with no
            # negation flip, confirms rather than corrects it, even if it
            # starts with "Update:".
            restates = (
                source_toks
                and len(shared_source) == len(source_toks)
                and not value_conflict
                and negated == source_negated
            )
            substantive = bool(
                {_stem(c) for c in _SUBSTANTIVE_CUES}
                & {_stem(t) for t in _raw_tokens(line)}
            )
            completion = bool(
                {"fix", "repair", "install", "done", "complete", "finish",
                 "have", "has", "got", "receive", "deliver", "arrive"}
                & {_stem(t) for t in _raw_tokens(line)}
            ) and bool(
                {"need", "want", "require", "missing"} & set(_raw_tokens(source_line))
            )
            if restates and not (
                negated != source_negated or antonym or completion
                or substantive
            ):
                # A restatement confirms the claim, even under "Update:".
                # But "deck stairs now have cedar treads" completes a
                # "need" claim, so that one still bears on it.
                continue

            overlap = len(shared)
            source_overlap = len(shared_source)
            weighted = (
                sum(weight(t) for t in shared_source)
                / max(sum(weight(t) for t in source_toks), 1e-9)
                if source_toks else 0.0
            )
            bears = False
            if completion and source_overlap >= 2:
                bears = True
            elif negated != source_negated and source_overlap >= 2:
                bears = True
            elif antonym and source_overlap >= 2:
                bears = True
            elif (
                value_conflict
                and len({t for t in shared_source
                         if t not in {_stem(v) for v in _VALUE_WORDS}}) >= 2
                and weighted >= 0.3
            ):
                bears = True
            elif cue == 2 and source_overlap >= 2:
                bears = True
            elif cue == 2 and overlap >= 3 and source_overlap >= 1:
                bears = True
            elif cue == 1 and source_overlap >= 3:
                bears = True
            elif (
                source_toks
                and toks
                and len(shared_source) >= 3
                and len(shared_source) / len(source_toks | toks) >= 0.5
                and (toks - source_toks)
            ):
                # Same frame, one piece swapped: "deck stairs need pine
                # treads" against a cedar claim, with no cue word at all.
                bears = True
            elif (
                source_toks
                and toks
                and len(shared_source) / len(source_toks | toks) >= 0.45
                and (value_conflict or negated != source_negated or antonym)
            ):
                bears = True
            if bears:
                score = weighted + 0.1 * cue + 0.05 * overlap
                if score > best_score:
                    best = (name, line)
                    best_score = score
        return best
