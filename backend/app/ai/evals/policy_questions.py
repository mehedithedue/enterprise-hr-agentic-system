"""40 questions that score policy search, with the sections that answer them.

The answers come from the policies, never from what search finds. Don't change a question because
search gets it wrong: that is what it is for. Change one only when its answer is wrong.
"""

from dataclasses import dataclass

from app.models import Role


@dataclass(frozen=True)
class Answer:
    policy: str  # The policy ID
    section: str
    fact: str  # Copied from the section, so a test notices when a policy changes


@dataclass(frozen=True)
class PolicyQuestion:
    text: str
    asked_by: Role
    answers: tuple[Answer, ...] = ()  # Each one is enough. None means that nothing they may read is
    about_company: bool = True  # When False, the right answer is a polite no, without a ticket


def _ask(text: str, *answers: tuple[str, str, str], by: Role = Role.EMPLOYEE) -> PolicyQuestion:
    return PolicyQuestion(text, by, tuple(Answer(*answer) for answer in answers))


QUESTIONS: list[PolicyQuestion] = [
    # Leave
    _ask(
        "holidays I didn't take",
        ("HR-LEAVE-001", "4", "carry over a maximum of 5 unused vacation days"),
    ),
    _ask(
        "I got the flu while on vacation",
        ("HR-LEAVE-001", "9", "affected vacation days be reclassified as sick leave"),
    ),
    _ask(
        "How long before a two week vacation do I have to ask?",
        ("HR-LEAVE-001", "5", "6–10 working days 4 weeks"),
    ),
    _ask("How many sick days do I get?", ("HR-LEAVE-003", "2", "10 paid sick days")),
    _ask(
        "Do I need a doctor's note if I'm off for two days?",
        ("HR-LEAVE-003", "4", "No note is needed for absences of up to 3 consecutive working days"),
    ),
    _ask(
        "My grandmother died. Do I have to take the days off in a row?",
        ("HR-LEAVE-004", "3", "The days do not need to be taken in a row"),
    ),
    _ask(
        "I have been called for jury duty",
        ("HR-LEAVE-004", "2", "Jury duty or court witness As long as the court requires"),
    ),
    _ask(
        "I'm having a baby, how long can I be away?",
        ("HR-LEAVE-004", "4", "pregnancy leave of up to 17 weeks"),
        ("HR-LEAVE-004", "2", "Pregnancy Up to 17 weeks"),
    ),
    # Working time and place
    _ask(
        "Can I work from my parents' house in Spain for a week?",
        ("HR-ATT-002", "3", "Another country 10 working days a year"),
    ),
    _ask(
        "Will the company pay for a desk at home?",
        ("HR-ATT-002", "4", "up to 400 Canadian dollars once for a desk or chair"),
    ),
    _ask(
        "Do I have to answer my boss at night?",
        ("HR-ATT-003", "2", "Nobody is expected to read or answer messages outside"),
    ),
    _ask(
        "Is the company watching me through my webcam?",
        ("HR-ATT-003", "7", "does not record keystrokes, take screenshots, switch on cameras"),
    ),
    _ask(
        "Do I get extra money when I work more than 44 hours?",
        ("HR-ATT-001", "4", "1.5 times their regular rate for hours above 44"),
    ),
    # Benefits, reviews, and joining or leaving
    _ask("physiotherapy", ("HR-BEN-001", "2", "Physiotherapy and massage 80%")),
    _ask(
        "I just joined. When does my dental coverage start?",
        ("HR-BEN-001", "1", "first day of the month after 3 months of employment"),
    ),
    _ask(
        "I think my rating is unfair, what can I do?",
        ("HR-PER-001", "7", "Add your comments to the review within 10 business days"),
    ),
    _ask(
        "How much notice do I give if I want to quit?",
        ("HR-OFF-001", "1", "Employees 2 weeks"),
    ),
    # Conduct, security and safety
    _ask("Can I wear jeans to the office?", ("HR-CON-003", "1", "clean jeans and sneakers")),
    _ask(
        "A supplier sent me a bottle of wine worth 100 dollars",
        ("HR-CON-001", "4", "76 to 200 Canadian dollars Needs the manager's approval"),
    ),
    _ask(
        "Is it okay that a colleague jokes about my accent?",
        ("HR-CON-002", "2", "Jokes, names, or comments about a person's origin"),
        ("HR-CON-001", "2", "unwelcome comments, jokes, messages"),
    ),
    _ask(
        "I lost my work phone on the bus",
        ("HR-CON-003", "7", "Report a lost phone to IT within 1 hour"),
        ("IT-SEC-001", "2", "Report a lost or stolen device to IT within 1 hour"),
    ),
    _ask(
        "Can I paste customer data into ChatGPT?",
        ("IT-SEC-001", "5", "Never paste confidential or restricted information"),
    ),
    _ask("How long should my password be?", ("IT-SEC-001", "1", "at least 14 characters")),
    _ask(
        "I tripped over a cable and hurt my knee",
        ("HR-SAF-001", "5", "Tell your manager, even if the injury seems small"),
    ),
    # Naming a policy or a section
    _ask(
        "What does HR-ONB-001 say about a longer probation?",
        ("HR-ONB-001", "4", "It may last no more than 3 further months"),
    ),
    _ask(
        "section 6 of the code of conduct",
        ("HR-CON-001", "6", "make clear that opinions are their own"),
    ),
    # Policies that only some people may read
    _ask(
        "How many people on my team can be away at the same time?",
        ("HR-LEAVE-002", "2", "At least 50% of a team's scheduled working capacity"),
        by=Role.MANAGER,
    ),
    _ask(
        "Someone on my team keeps missing deadlines, what do I do first?",
        ("HR-MGR-001", "1", "First ask whether the person knows what is expected"),
        ("HR-MGR-001", "3", "Speak within 5 business days of noticing a pattern"),
        by=Role.MANAGER,
    ),
    _ask(
        "How much notice do we give someone we let go after two years?",
        ("HR-MGR-002", "3", "1 year to less than 3 years 2 weeks"),
        by=Role.MANAGER,
    ),
    _ask(
        "Who do I interview first, the witness or the person who complained?",
        ("HR-INT-001", "4", "Interview the reporter first, then the witnesses"),
        by=Role.HR_ADMIN,
    ),
    # No policy answers these
    _ask("Can I bring my dog to work?"),
    _ask("where do I leave my bike"),  # Not the "leave" that means time off
    _ask("What is the wifi password for guests?"),
    _ask("When is the Christmas party?"),
    _ask("Can I buy shares in the company?"),
    _ask("Is there a gym I can use?"),
    PolicyQuestion("What will the weather be like tomorrow?", Role.EMPLOYEE, about_company=False),
    # An answer exists, but not for this person
    _ask("How much notice do we give someone we let go after two years?"),
    _ask("What does HR-INT-001 say about interviews?", by=Role.MANAGER),
    # No policy has this ID, though another one does explain overtime
    _ask("What does HR-NOPE-001 say about overtime?"),
]
