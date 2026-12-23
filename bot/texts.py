ADDRESS = "123 Main Street, New York"
PHONE = "+1 202-555-0123"
MAP = "https://www.google.com/maps/search/?api=1&query=123+Main+Street+New+York"
CONTACT = "https://t.me/slotly_example"
SERVICES = [
    ("Classic Haircut", 30, 2500),
    ("Skin Fade", 45, 3500),
    ("Beard Trim", 20, 1500),
    ("Haircut & Beard", 60, 4500),
    ("Kids Haircut", 30, 2000),
    ("Premium Grooming", 90, 6500),
]
STAFF = ["James Carter", "Oliver Bennett", "Daniel Brooks"]
FAQ = [
    ("How to book", "Choose a service, barber and time. Review your details and confirm."),
    ("Cancellation", "Open My Bookings and select Cancel. For late changes, contact us."),
    (
        "Rescheduling",
        "Choose Reschedule in My Bookings. Your original time stays reserved until you confirm.",
    ),
    ("Payment", "Pay at the shop after your visit. Prices are in USD."),
    (
        "Reminders",
        "We send reminders 24 hours and 2 hours before your visit. Manage them in Profile.",
    ),
]
HOME = "<b>Welcome to Slotly 👋</b>\nBook a haircut, check prices or manage your next visit."
MENU = [
    [("Book Appointment", "book")],
    [("My Bookings", "mine"), ("Services", "services")],
    [("Profile", "profile"), ("Contact", "contact")],
    [("FAQ", "faq")],
]
BACK = "Back"
CANCEL = "Cancel"
MAIN = "Main Menu"
UNKNOWN = "Choose an option below or use /start to return home."
PRICES = "<b>Services &amp; prices</b>"
FIND = f"<b>Visit us</b>\n{ADDRESS}\n{PHONE}\nMon–Sat · 09:00–19:00"
LINKS = [[("Open Map", MAP), ("Contact Us", CONTACT)]]
QUESTIONS = "<b>Frequently asked questions</b>"


def service(name: str, minutes: int, cents: int) -> str:
    return f"{name} · {minutes} min · ${cents / 100:.2f}"


CHOOSE = "<b>Choose a service</b>"
BARBER = "<b>Choose your barber</b>"
ANY = "Any Available"
DATE = "<b>Choose a date</b>\nShop time: {}. A dash means no openings."
TIME = "<b>{}</b>\nChoose a time · {}"
WEEK = "Mo Tu We Th Fr Sa Su".split()
FULL = "No openings on this date. Try another day or join the waitlist."
JOIN = "Join Waitlist"
NO_SLOT = "That time is no longer available. Please choose another slot."
NAME = "What name should we put on the booking?"
NUMBER = "Enter your phone with the country code, e.g. +12025550123."
SHARE = "Share Contact"
RECEIVED = "Contact received."
BAD_NAME = "Enter a name with at least one letter, up to 60 characters."
BAD_PHONE = "Use your own contact or enter + followed by 8–15 digits."
NOTE = "Anything we should know? Add a note or skip this step."
BAD_NOTE = "Enter up to 300 characters or choose Skip."
SKIP = "Skip"
CONFIRM = "Confirm Booking"
EDIT = "Edit Details"
REVIEW = "<b>Review your appointment</b>\n{} · {} · ${:.2f}\n{} · {}\n{} · {} {}"
STALE = "This option has expired or is unavailable. Please reopen the menu."
SAVED = "<b>Saved</b>"
NO_SERVICES = "No services are available right now. Please contact us."
PROF = "<b>Your profile</b>\n{} · {}\nBookings: {} · Joined {}"
EDIT_NAME = "Edit Name"
EDIT_PHONE = "Edit Phone"
REMIND = ["Reminders: Off", "Reminders: On"]
STATUS = dict(
    pending="Pending",
    confirmed="Confirmed",
    completed="Completed",
    declined="Declined",
    cancelled="Cancelled",
    no_show="No-show",
)
DETAIL = "<b>#{} · {}</b>\n{} · {} · ${:.2f}\n{} · {}\n{}"
MINE = "My Bookings"
UPCOMING = "Upcoming"
HISTORY = "History"
WAIT = "Waitlist"
EMPTY = "Nothing here yet."
MOVE = "Reschedule"
REMOVE = "Cancel Booking"
ICS = "Add to Calendar"
REPEAT = "Book Again"
RATE = "Leave Review"
SURE = "Cancel this appointment?"
YES = "Yes, Cancel"
LATE = "For late changes, please contact us."
PREVIOUS = "‹ Previous"
NEXT = "Next ›"
FORMAT = "%a, %b %d, %Y · %H:%M %Z"
MONTH = "%B %Y"
BOOK = "Book Now"
TOO_FAST = "One moment, please."
ERROR = "Something went wrong. Please try again or contact us."
ALERT = "Slotly error: {}"
DENIED = "Access denied."
ID = "Your Telegram ID: <code>{}</code>"
PRIVATE = "Please use this bot in a private chat."
ATTEND = "I'll Be There"
THANKS = "Thank you! Your response has been saved."
ADMIN = "Admin Dashboard"
VIEW = "View Details"
APPROVE = "Confirm"
DECLINE = "Decline"
DONE = "Completed"
ABSENT = "No-show"
ROUTE = "Directions"
RETRY = "Try Again"
EVENTS = dict(
    new="New appointment",
    moved="Appointment rescheduled",
    confirmed="Appointment confirmed",
    declined="Appointment declined",
    cancelled="Appointment cancelled",
    completed="Visit completed",
    no_show="Missed appointment",
    remind24="See you tomorrow!",
    remind2="Your visit is in two hours",
    review="How was your visit?",
)
OPENING = "A time opened up on {} for {}. Check availability before booking."
MORNING = "<b>Today at the shop</b>\n{}"
RATING = "How was your visit? Choose a rating from 1 to 5."
FEEDBACK = "Add a short review (up to 300 characters) or skip."
LEAVE = "Leave Waitlist"
ATTENDED = "Client confirmed attendance"
ADMIN_MENU = [
    [("Statistics", "admin:stats"), ("Bookings", "admin:bookings")],
    [("Services", "admin:services"), ("Barbers", "admin:barbers")],
    [("Schedule", "admin:barbers"), ("Clients", "admin:clients")],
    [("Broadcast", "admin:broadcast"), ("Reviews", "admin:reviews")],
    [("Export CSV", "admin:export"), ("Waitlist", "admin:waitlist")],
    [(MAIN, "home")],
]
NEW = "New Booking"
TODAY = "Today"
TOMORROW = "Tomorrow"
SELECT_DATE = "Choose Date"
SEARCH = "Find Client"
MISSED = "Frequent No-shows"
ADD = "Add"
DISABLE = "Disable"
ENABLE = "Enable"
BLOCK = "Block"
UNBLOCK = "Unblock"
UPDATE = "Edit"
HOURS = "Hours"
BREAK = "Break"
CLOSE = "Block Time"
BLOCKS = "Blocked Times"
SKILLS = "Services"
DELETE = "Remove"
ALL = "All Time"
WEEKLY = "Last 7 Days"
STATS = "<b>Clients: {}</b> · Bookings: {}\nToday: {} · Last 7 days: {} · All: {}\nCancelled: {} · Revenue: ${:.2f}\nTop service: {}"
WORKLOAD = "{} · {} bookings · {} h"
CLIENT = "<b>{}</b> · <code>{}</code>\n{} · No-shows: {}"
MEMBER = "<b>#{}</b> · {}\n{}"
PROMPTS = {
    "services": "Send name | minutes | USD, e.g. Classic Haircut | 30 | 25.00",
    "barbers": "Enter the barber’s name.",
    "hours": "Send weekday and hours: Mon 09:00 19:00 or Mon off.",
    "break": "Send a break: Mon 13:00 14:00 or Mon off to clear it.",
    "block": "Send YYYY-MM-DD or YYYY-MM-DD HH:MM HH:MM in shop time.",
    "search": "Enter the client’s Telegram ID.",
    "date": "Enter a date: YYYY-MM-DD.",
    "export": "Enter two dates: YYYY-MM-DD YYYY-MM-DD (inclusive).",
    "broadcast": "Send text or one photo with an optional caption.",
}
INVALID = "Please check the format and try again."
CONFLICT = "An appointment overlaps this block. Move or cancel it first."
NOT_FOUND = "No matching client. Check the ID and try again."
PREVIEW = "Send this message to all reachable clients?"
SEND = "Send Broadcast"
SENDING = "Sending your broadcast. A report will follow."
REPORT = "<b>Broadcast complete</b>\nDelivered: {}\nSkipped: {}\nFailed: {}"
OFF = "Off"
DAY_NAMES = "Mon Tue Wed Thu Fri Sat Sun".split()
LIMIT = "Use up to 4,096 characters for text or 1,024 for a caption."
EMPTY_SLOT = "No matching entries."
MANUAL = "Book for Client"
ALL_BOOKINGS = "All Bookings"
LOAD = "Workload"
HOURS_TITLE = "Weekly schedule · {}"
KEYBOARD_CLOSED = "Contact sharing closed."
SHARE_HINT = "You can also tap Share Contact below."
