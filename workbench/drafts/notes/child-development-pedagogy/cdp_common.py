"""Shared constants for the child-development-pedagogy parts (not a part; imported by them)."""
from notes_lib import units, unit_id

SUBJ = 'child-development-pedagogy'
_ROWS = units(SUBJ)


def uid(topic_prefix, name):
    """Unit id for (topic name prefix, microtopic name); fails loudly if not exactly one match."""
    m = [r for r in _ROWS if r['topic_name'].startswith(topic_prefix) and r['microtopic_name'] == name]
    assert len(m) == 1, (topic_prefix, name, len(m))
    return unit_id(m[0])


CTET = "CTET Information Bulletin: syllabus for Child Development and Pedagogy (CBSE)"
NCF05 = "National Curriculum Framework 2005 (NCERT)"
NCFSE = "National Curriculum Framework for School Education 2023 (NCERT)"
NEP = "National Education Policy 2020 (Ministry of Education)"
RTE = "Right of Children to Free and Compulsory Education Act, 2009"
RPWD = "Rights of Persons with Disabilities Act, 2016"


def add_extra(notes, *extras):
    """Insert extra sections (dicts keyed by card_code) just before each note's final how-asked section."""
    for n in notes:
        add = [sec for ex in extras for sec in ex.get(n['card_code'], [])]
        if add:
            n['sections'][-1:-1] = add
    return notes
