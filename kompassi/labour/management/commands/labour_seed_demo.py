import logging
import random
import unicodedata
from datetime import date, datetime, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.timezone import now

from kompassi.core.models import Event, Person
from kompassi.labour.models import JobCategory, LabourEventMeta, PersonnelClass, Signup
from kompassi.labour.models.roster import Job, Shift, WorkPeriod

logger = logging.getLogger(__name__)

DEMO_PASSWORD = "mahti"
RNG_SEED = 20260612

FIGURES = [
    ("Winston", "Churchill", 1874),
    ("Napoleon", "Bonaparte", 1769),
    ("George", "Washington", 1732),
    ("Thomas", "Jefferson", 1743),
    ("Benjamin", "Franklin", 1706),
    ("Alexander", "Hamilton", 1755),
    ("Abraham", "Lincoln", 1809),
    ("Ulysses", "Grant", 1822),
    ("Theodore", "Roosevelt", 1858),
    ("Franklin", "Roosevelt", 1882),
    ("John", "Kennedy", 1917),
    ("Dwight", "Eisenhower", 1890),
    ("Charles", "de Gaulle", 1890),
    ("David", "Ben-Gurion", 1886),
    ("Golda", "Meir", 1898),
    ("Mohandas", "Gandhi", 1869),
    ("Nelson", "Mandela", 1918),
    ("Martin", "Luther King", 1929),
    ("Otto", "von Bismarck", 1815),
    ("Klemens", "von Metternich", 1773),
    ("Giuseppe", "Garibaldi", 1807),
    ("Simon", "Bolivar", 1783),
    ("Jose", "de San Martin", 1778),
    ("Catherine", "the Great", 1729),
    ("Peter", "the Great", 1672),
    ("Frederick", "the Great", 1712),
    ("Elizabeth", "I", 1533),
    ("Henry", "VIII", 1491),
    ("Louis", "XIV", 1638),
    ("Victoria", "I", 1819),
    ("Suleiman", "the Magnificent", 1494),
    ("Akbar", "the Great", 1542),
    ("Yusuf", "Saladin", 1137),
    ("Richard", "Lionheart", 1157),
    ("Carolus", "Magnus", 742),
    ("Ivan", "IV", 1530),
    ("Kublai", "Khan", 1215),
    ("Timur", "Lame", 1336),
    ("Christopher", "Columbus", 1451),
    ("Ferdinand", "Magellan", 1480),
    ("James", "Cook", 1728),
    ("Marco", "Polo", 1254),
    ("Muhammad", "ibn Battuta", 1304),
    ("David", "Livingstone", 1813),
    ("Henry", "Stanley", 1841),
    ("Robert", "Peary", 1856),
    ("Roald", "Amundsen", 1872),
    ("Robert", "Scott", 1868),
    ("Ernest", "Shackleton", 1874),
    ("Edmund", "Hillary", 1919),
    ("Jacques", "Cousteau", 1910),
    ("Thor", "Heyerdahl", 1914),
    ("Yuri", "Gagarin", 1934),
    ("Neil", "Armstrong", 1930),
    ("Buzz", "Aldrin", 1930),
    ("Isaac", "Newton", 1643),
    ("Galileo", "Galilei", 1564),
    ("Charles", "Darwin", 1809),
    ("Albert", "Einstein", 1879),
    ("Nikola", "Tesla", 1856),
    ("Marie", "Curie", 1867),
    ("Louis", "Pasteur", 1822),
    ("Alexander", "Fleming", 1881),
    ("Francis", "Crick", 1916),
    ("James", "Watson", 1928),
    ("Rosalind", "Franklin", 1920),
    ("Dmitri", "Mendeleev", 1834),
    ("Ivan", "Pavlov", 1849),
    ("Wilhelm", "Rontgen", 1845),
    ("Niels", "Bohr", 1885),
    ("Werner", "Heisenberg", 1901),
    ("Erwin", "Schrodinger", 1887),
    ("Enrico", "Fermi", 1901),
    ("Kurt", "Godel", 1906),
    ("Alan", "Turing", 1912),
    ("Ada", "Lovelace", 1815),
    ("Emmy", "Noether", 1882),
    ("Sophie", "Germain", 1776),
    ("Nicolaus", "Copernicus", 1473),
    ("Johannes", "Kepler", 1571),
    ("Tycho", "Brahe", 1546),
    ("Antoine", "Lavoisier", 1743),
    ("Leonardo", "Fibonacci", 1170),
    ("Carl", "Linnaeus", 1707),
    ("Michael", "Faraday", 1791),
    ("Gregor", "Mendel", 1822),
    ("James", "Maxwell", 1831),
    ("Heinrich", "Hertz", 1857),
    ("Max", "Planck", 1858),
    ("Pierre", "Curie", 1859),
    ("Maria", "Merian", 1647),
    ("Caroline", "Herschel", 1750),
    ("Mary", "Anning", 1799),
    ("Elizabeth", "Blackwell", 1816),
    ("Sofia", "Kovalevskaya", 1850),
    ("Lise", "Meitner", 1878),
    ("Gertrude", "Elion", 1918),
    ("Ida", "Noddack", 1896),
    ("Dorothy", "Hodgkin", 1910),
    ("Rita", "Levi-Montalcini", 1909),
    ("Rosalyn", "Yalow", 1921),
    ("Chien-Shiung", "Wu", 1912),
    ("Vera", "Rubin", 1928),
    ("Jocelyn", "Bell", 1943),
    ("Thomas", "Edison", 1847),
    ("Alexander", "Bell", 1847),
    ("Orville", "Wright", 1871),
    ("Henry", "Ford", 1863),
    ("Karl", "Benz", 1844),
    ("Rudolf", "Diesel", 1858),
    ("Guglielmo", "Marconi", 1874),
    ("George", "Westinghouse", 1846),
    ("George", "Stephenson", 1781),
    ("Isambard", "Brunel", 1806),
    ("Gustave", "Eiffel", 1832),
    ("Nikolaus", "Otto", 1832),
    ("Wilbur", "Wright", 1867),
    ("William", "Shakespeare", 1564),
    ("Jane", "Austen", 1775),
    ("Charles", "Dickens", 1812),
    ("Charlotte", "Bronte", 1816),
    ("Edgar", "Poe", 1809),
    ("Victor", "Hugo", 1802),
    ("Leo", "Tolstoy", 1828),
    ("Fyodor", "Dostoevsky", 1821),
    ("Henrik", "Ibsen", 1828),
    ("Samuel", "Clemens", 1835),
    ("Oscar", "Wilde", 1854),
    ("James", "Joyce", 1882),
    ("Virginia", "Woolf", 1882),
    ("Eric", "Blair", 1903),
    ("Ernest", "Hemingway", 1899),
    ("Scott", "Fitzgerald", 1896),
    ("Ronald", "Tolkien", 1892),
    ("Clive", "Lewis", 1898),
    ("Bernard", "Shaw", 1856),
    ("Franz", "Kafka", 1883),
    ("Marcel", "Proust", 1871),
    ("Jorge", "Borges", 1899),
    ("Pablo", "Neruda", 1904),
    ("Roald", "Dahl", 1916),
    ("Antoine", "de Saint-Exupery", 1900),
    ("Agatha", "Christie", 1890),
    ("Arthur", "Conan Doyle", 1859),
    ("Bram", "Stoker", 1847),
    ("Mary", "Shelley", 1797),
    ("Emily", "Bronte", 1818),
    ("Mary", "Eliot", 1819),
    ("Louisa", "Alcott", 1832),
    ("Harper", "Lee", 1926),
    ("Toni", "Morrison", 1931),
    ("Ursula", "Le Guin", 1929),
    ("Sylvia", "Plath", 1932),
    ("Anne", "Frank", 1929),
    ("Maya", "Angelou", 1928),
    ("Wislawa", "Szymborska", 1923),
    ("Ludwig", "Beethoven", 1770),
    ("Wolfgang", "Mozart", 1756),
    ("Frederic", "Chopin", 1810),
    ("Franz", "Liszt", 1811),
    ("Richard", "Wagner", 1813),
    ("Giuseppe", "Verdi", 1813),
    ("Pyotr", "Tchaikovsky", 1840),
    ("Igor", "Stravinsky", 1882),
    ("Sergei", "Rachmaninoff", 1873),
    ("Johann", "Bach", 1685),
    ("Leonardo", "da Vinci", 1452),
    ("Michelangelo", "Buonarroti", 1475),
    ("Rembrandt", "van Rijn", 1606),
    ("Johannes", "Vermeer", 1632),
    ("Vincent", "van Gogh", 1853),
    ("Claude", "Monet", 1840),
    ("Pablo", "Picasso", 1881),
    ("Salvador", "Dali", 1904),
    ("Frida", "Kahlo", 1907),
    ("Edvard", "Munch", 1863),
    ("Gustav", "Klimt", 1862),
    ("Pierre", "Renoir", 1841),
    ("Paul", "Cezanne", 1839),
    ("Paul", "Gauguin", 1848),
    ("Henri", "Matisse", 1869),
    ("Wassily", "Kandinsky", 1866),
    ("Piet", "Mondrian", 1872),
    ("Andy", "Warhol", 1928),
    ("Katsushika", "Hokusai", 1760),
    ("Ando", "Hiroshige", 1797),
    ("Rene", "Descartes", 1596),
    ("Baruch", "Spinoza", 1632),
    ("John", "Locke", 1632),
    ("Francois", "Voltaire", 1694),
    ("Jean-Jacques", "Rousseau", 1712),
    ("Immanuel", "Kant", 1724),
    ("Georg", "Hegel", 1770),
    ("Karl", "Marx", 1818),
    ("Friedrich", "Nietzsche", 1844),
    ("Ludwig", "Wittgenstein", 1889),
    ("Simone", "de Beauvoir", 1908),
    ("Albert", "Camus", 1913),
    ("Hannah", "Arendt", 1906),
    ("Carl", "Mannerheim", 1867),
    ("Jean", "Sibelius", 1865),
    ("Akseli", "Gallen-Kallela", 1865),
    ("Alvar", "Aalto", 1898),
    ("Elias", "Lonnrot", 1802),
    ("Johan", "Runeberg", 1804),
    ("Johan", "Snellman", 1806),
    ("Zacharias", "Topelius", 1818),
    ("Minna", "Canth", 1844),
    ("Eino", "Leino", 1878),
    ("Vaino", "Linna", 1920),
    ("Tove", "Jansson", 1914),
    ("Paavo", "Nurmi", 1897),
    ("Arvo", "Ylppo", 1887),
    ("Waino", "Aaltonen", 1894),
    ("Anders", "Chydenius", 1729),
    ("Ville", "Vallgren", 1855),
    ("Carl", "Gottlund", 1796),
]

VOLUNTEER_STATE_DISTRIBUTION = [
    ("confirmation", 60),
    ("accepted", 50),
    ("new", 35),
    ("finished", 30),
    ("arrived", 10),
    ("cancelled", 8),
    ("rejected", 4),
    ("no_show", 3),
]
MANAGER_STATE_DISTRIBUTION = [
    ("confirmation", 20),
    ("finished", 10),
]
ADMIN_STATE_DISTRIBUTION = [
    ("arrived", 15),
    ("finished", 5),
]

ACCEPTED_STATES = {
    "accepted",
    "confirmation",
    "finished",
    "complained",
    "arrived",
    "honr_discharged",
    "dish_discharged",
    "no_show",
}

STATE_TIME_FIELDS_BY_STATE = {
    "accepted": ["time_accepted"],
    "confirmation": ["time_accepted", "time_confirmation_requested"],
    "finished": ["time_accepted", "time_confirmation_requested", "time_finished"],
    "complained": ["time_accepted", "time_confirmation_requested", "time_finished", "time_complained"],
    "arrived": ["time_accepted", "time_confirmation_requested", "time_finished", "time_arrived"],
    "honr_discharged": ["time_accepted", "time_finished", "time_arrived", "time_work_accepted"],
    "dish_discharged": ["time_accepted", "time_finished", "time_arrived", "time_reprimanded"],
    "no_show": ["time_accepted", "time_finished", "time_reprimanded"],
    "rejected": ["time_rejected"],
    "cancelled": ["time_cancelled"],
}

ADMIN_CATEGORY_KEYWORDS = ("info", "ilmoittautuminen", "ilmo", "ensiapu", "first aid", "vastaanotto")


def sanitize_nick_part(name):
    normalized = unicodedata.normalize("NFKD", name)
    return "".join(c for c in normalized.encode("ascii", "ignore").decode() if c.isalpha())


def generate_nicks(count, rng):
    nicks = []
    used = set()
    order = FIGURES[:]
    rng.shuffle(order)
    i = 0
    while len(nicks) < count:
        first_name, last_name, birth_year = order[i % len(order)]
        year_suffix = f"{birth_year % 100:02d}"
        candidates = [f"{sanitize_nick_part(first_name)}{year_suffix}", f"{sanitize_nick_part(last_name)}{year_suffix}"]
        for candidate in candidates:
            if candidate and candidate not in used:
                used.add(candidate)
                nicks.append(candidate)
                break
        else:
            suffix = 2
            candidate = f"{candidates[0]}{suffix}"
            while candidate in used:
                suffix += 1
                candidate = f"{candidates[0]}{suffix}"
            used.add(candidate)
            nicks.append(candidate)
        i += 1
    return nicks


def create_person(nick, first_name, last_name, birth_year):
    User = get_user_model()
    user, _created = User.objects.get_or_create(
        username=nick,
        defaults=dict(
            first_name=first_name,
            last_name=last_name,
            email=f"{nick.lower()}@example.com",
        ),
    )
    if not user.has_usable_password():
        user.set_password(DEMO_PASSWORD)
        user.save()
    person, _created = Person.objects.get_or_create(
        user=user,
        defaults=dict(
            first_name=first_name,
            surname=last_name,
            nick=nick,
            email=user.email,
            birth_date=date(birth_year, 6, 15) if birth_year >= 1800 else None,
        ),
    )
    return person


def apply_state(signup, state_name, rng):
    signup.state = state_name
    for time_field in STATE_TIME_FIELDS_BY_STATE.get(state_name, []):
        setattr(signup, time_field, now() - timedelta(days=rng.randint(1, 30)))
    signup.save()


def create_shifts(signup, job, work_begins, work_ends, rng):
    busy = []
    days = max((work_ends.date() - work_begins.date()).days, 1)
    for _shift_index in range(rng.randint(2, 4)):
        for _attempt in range(10):
            day = work_begins.date() + timedelta(days=rng.randint(0, days))
            start = datetime(day.year, day.month, day.day, rng.randint(8, 17), tzinfo=work_begins.tzinfo)
            hours = rng.randint(3, 6)
            end = start + timedelta(hours=hours)
            if end > work_ends:
                continue
            if any(start < busy_end and end > busy_start for busy_start, busy_end in busy):
                continue
            busy.append((start, end))
            Shift.objects.get_or_create(
                job=job,
                signup=signup,
                start_time=start,
                defaults=dict(hours=hours),
            )
            break


class Command(BaseCommand):
    help = "Seed a development event with demo people, signups and shifts (DEBUG only)"

    def add_arguments(self, parser):
        parser.add_argument("--event", default=None, help="Event slug (default: first event with LabourEventMeta)")
        parser.add_argument("--flush", action="store_true", help="Delete previously seeded demo people first")

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("labour_seed_demo may only be run with DEBUG=1")

        rng = random.Random(RNG_SEED)

        if options["event"]:
            event = Event.objects.get(slug=options["event"])
        else:
            event = Event.objects.filter(labour_event_meta__isnull=False).first()
        if event is None:
            raise CommandError("No event with LabourEventMeta found; pass --event <slug>")
        try:
            labour_meta = event.labour_event_meta
        except LabourEventMeta.DoesNotExist:
            raise CommandError(f"Event {event.slug} has no LabourEventMeta; run manage.py setup first") from None

        all_nicks = generate_nicks(250, random.Random(RNG_SEED))
        if options["flush"]:
            get_user_model().objects.filter(username__in=all_nicks).delete()

        figures = FIGURES[:]
        rng.shuffle(figures)

        def next_person():
            nick = all_nicks[len(created_people)]
            first_name, last_name, birth_year = figures[len(created_people) % len(figures)]
            created_people.append(nick)
            return create_person(nick, first_name, last_name, birth_year)

        created_people = []

        worker_class, _ = PersonnelClass.objects.get_or_create(
            event=event,
            slug="tyovoima",
            defaults=dict(name="Työvoima", app_label="labour", priority=30),
        )
        underofficer_class, _ = PersonnelClass.objects.get_or_create(
            event=event,
            slug="vuorovastaava",
            defaults=dict(name="Vuorovastaava", app_label="labour", priority=20),
        )
        foreman_class, _ = PersonnelClass.objects.get_or_create(
            event=event,
            slug="vastaava",
            defaults=dict(name="Vastaava", app_label="labour", priority=10),
        )

        categories = list(JobCategory.objects.filter(event=event, public=True).order_by("name"))
        while len(categories) < 30:
            category = JobCategory.objects.create(event=event, name=f"Tehtäväalue {len(categories) + 1}")
            categories.append(category)
        for category in categories:
            category.personnel_classes.add(worker_class)
        categories = categories[:30]

        work_period, _ = WorkPeriod.objects.get_or_create(
            event=event,
            description="Koko tapahtuma",
            defaults=dict(start_time=labour_meta.work_begins, end_time=labour_meta.work_ends),
        )
        jobs = {}
        for category in categories:
            job, _ = Job.objects.get_or_create(job_category=category, title=category.name)
            jobs[category.pk] = job

        def make_signup(person, state_name, personnel_class, category_subset):
            signup, _created = Signup.objects.get_or_create(person=person, event=event)
            apply_state(signup, state_name, rng)
            signup.personnel_classes.set([personnel_class])
            signup.job_categories.set(category_subset)
            if state_name in ACCEPTED_STATES:
                signup.job_categories_accepted.set(category_subset)
            if state_name in {"accepted", "confirmation", "finished", "arrived"}:
                for category in category_subset[:1]:
                    create_shifts(signup, jobs[category.pk], work_period.start_time, work_period.end_time, rng)
            return signup

        volunteer_states = [state for state, count in VOLUNTEER_STATE_DISTRIBUTION for _ in range(count)]
        rng.shuffle(volunteer_states)
        for state_name in volunteer_states:
            person = next_person()
            chosen = rng.sample(categories, rng.randint(1, 2))
            make_signup(person, state_name, worker_class, chosen)

        manager_states = [state for state, count in MANAGER_STATE_DISTRIBUTION for _ in range(count)]
        rng.shuffle(manager_states)
        for index, state_name in enumerate(manager_states):
            person = next_person()
            personnel_class = foreman_class if index % 3 else underofficer_class
            make_signup(person, state_name, personnel_class, [categories[index % len(categories)]])

        admin_states = [state for state, count in ADMIN_STATE_DISTRIBUTION for _ in range(count)]
        rng.shuffle(admin_states)
        admin_categories = [
            category for category in categories if any(k in category.name.lower() for k in ADMIN_CATEGORY_KEYWORDS)
        ]
        for state_name in admin_states:
            person = next_person()
            if admin_categories:
                chosen = [admin_categories[rng.randrange(len(admin_categories))]]
            else:
                chosen = [categories[rng.randrange(len(categories))]]
            make_signup(person, state_name, worker_class, chosen)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(created_people)} demo people on {event.slug}: "
                f"{len(volunteer_states)} volunteers, {len(manager_states)} managers, {len(admin_states)} admins"
            )
        )
