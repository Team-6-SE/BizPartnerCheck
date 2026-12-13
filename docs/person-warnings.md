# SCRUM-65 – Person warning matching decision

This research-stage feature gives a **possible name match only**. It does not
establish identity or change the overall check result.

## Sources and people

Compare people in the structured **Firmenbuch `persons` field**, retaining their
roles, against **active natural-person** entries in the BMF Scheinunternehmen
feed. An entry must have a BMF birth date to classify it as a natural person;
no birth date of the Firmenbuch person is available or stored. Removed BMF
entries and companies are not matched. The BMF person's listed name, address,
and decision-final date are displayed as contextual details.

The story mentions **GISA** responsible persons, but the current GISA adapter
has no reliably validated structured responsible-person field. This research
implementation excludes GISA rather than inferring individuals from free text.
Adding GISA requires separately parsing, validating and testing that field.

## Matching rules

Lowercase/casefold, normalize accents, discard academic titles (Mag., Dr., Ing.,
DI, MBA, BSc, MSc etc.), then compare the **set of complete name words** in any
order. `Mag. Péter Novák` and `NOVÁK Péter` match. At least two distinct
name words are required; no partial names, fuzzy, phonetic, initial or substring
matching. Deduplicate warnings per person, role, source and BMF listed name.

This limits some false matches, **but cannot prove identity**: equal names can
belong to different people. Birth dates from Firmenbuch are not stored, so
matching is based only on the name. Every match is `needs_review` and requires
human verification. It is not a finding of wrongdoing.

## Scope and GDPR

The story also mentions persons associated with a BMF-listed **company**. The
current research decision handles a narrower case: a person **directly listed**
in BMF who also appears in Firmenbuch. It does not infer owners/directors of
listed companies from a separate register.

Treat names, roles and flags as personal data under GDPR: purpose limitation,
restricted access, data minimisation, retention limits, and human review apply.
Results are snapshotted in hashed evidence when the run finishes, so later
changes in the BMF list do not silently change historical warnings.

Note: short tokens such as `di`, `ma` and `ba` can also occur in real names (e.g. "Li Ma"), so title removal can produce false negatives. Review matching rules before using this for automatic decisions.
