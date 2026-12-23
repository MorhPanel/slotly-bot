# How Slotly schedules visits

`bot/main.py` routes private messages and button presses. The FSM saves dialog data in SQLite. Screen-specific buttons contain a short random key and are checked against the last screen's action list. Notification buttons can outlive a dialog; they use booking ownership, role checks and a revision number.

`bot/services/availability.py` calculates slots from each qualified barber's local weekly schedule. Appointments and blocks use UTC Unix seconds. Recurring hours are local `HH:MM` values and waitlist dates are local ISO dates. The calendar uses the business timezone even if the client is traveling.

1. Start at opening time and advance by the configured interval.
2. Reserve the full service and its cleanup time. Two intervals overlap if each starts before the other ends. Touching endpoints are allowed.
3. Exclude breaks, blocks and occupied intervals, then apply the lead time. The second copy of an ambiguous clock time is suppressed during fall-back.
4. Combine available barber IDs by timestamp. **Any Available** chooses the first eligible barber by ID at commit time. The assigned barber can change between review and confirmation.

Example: a 10:00–10:30 haircut with 10 minutes of cleanup rules out a 09:30 haircut and a 10:30 start. With a 15-minute grid, 09:15 and 10:45 fit. With lunch at 13:00, the last 60-minute visit before lunch starts at 11:45.

## Consistency

`bot/services/booking.py` opens `BEGIN IMMEDIATE` on a separate connection, reloads availability, validates the requested time, then writes the booking and its notification jobs in one transaction. Rescheduling ignores only the original visit, and checks its revision again. Competing submissions serialize. SQLite WAL allows concurrent readers. A PostgreSQL port needs new queries and equivalent locking or exclusion constraints.

Pending appointments hold capacity until an admin acts. Confirmation, cancellation and moves invalidate earlier scheduled reminders. A client cannot hold overlapping visits. Manual walk-ins have no user ID and cannot receive Telegram messages.

## Delivery and limits

APScheduler checks outstanding jobs every three seconds, the waitlist every minute and the current day's schedule at 08:00. Reminders are created only for future thresholds. A late 24-hour reminder is discarded inside the two-hour window. A waitlist notice is an invitation, not a reservation.

Run one polling process. Delivery is best effort: a crash between Telegram accepting a message and the database update can produce a duplicate. Failed notification jobs retry up to five processing attempts. Daily summaries missed while offline are not replayed. Interrupted broadcasts are marked interrupted and require manual review. Staff who are not admins receive notifications for their own visits and have no dashboard access.

This example handles a single shop, one daily shift and one editable break per weekday per barber. The database contains names, phone numbers, notes and dialog state. Define consent, retention, deletion and backup policies before using it with real clients.
