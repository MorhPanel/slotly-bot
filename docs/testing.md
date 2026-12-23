# Pre-launch checklist

Use a separate bot, a disposable database, two client accounts and one administrator. All participants should send `/start` first. Replace demo contact links before launch.

1. **Menu:** open Contact, Services and FAQ, then go back. Send unrelated text and check that the menu returns. Tap an older button after `/start`; expect an expired-action notice.
2. **Registration:** send `/start` twice. The same account should appear once under Clients. Restart the process mid-form and continue.
3. **Calendar:** try a Sunday and a lunch break. Check the last available slot before closing. Compare a 20-minute trim with a 90-minute visit.
4. **Booking:** choose a service and barber. Try a blank name and a malformed phone, then use your own shared contact. Skip notes, verify the summary and confirm.
5. **Concurrency:** have two clients review the same barber and time. Confirm together. Only one should succeed. Repeat with different barbers; both should succeed.
6. **Changes:** open My Bookings → Upcoming. Download the `.ics`, verify its timezone, move the visit, then cancel. Check that the old slot reopens and cancellation requires confirmation. Try changing a visit inside the cutoff.
7. **Approvals:** restart with `AUTO_CONFIRM=false`. Test approval and rejection from an admin alert. An ordinary account must be denied `/admin`.
8. **Reminders:** book just over 24 hours ahead, restart before the threshold and check the attendance buttons. Repeat just over two hours ahead for directions. Check Profile → Reminders.
9. **Schedule:** block a free day, join the waitlist for that barber and reopen the day. Expect an alert within a minute. Leave a different waitlist via My Bookings.
10. **Staff:** add a service and assign it to one barber. Change weekly hours and verify the calendar. Make a manual booking and a booking for a linked client.
11. **Reviews:** mark a past confirmed visit completed. Submit one rating and a comment. Verify it under Reviews and check that a duplicate is disallowed. Mark another visit as a no-show.
12. **Broadcast:** use test accounts only. Preview text and a photo, cancel, then send. Check the delivery summary with one account blocking the bot.
13. **Export:** export the date range and inspect local times, totals and escaped cells. Delete test exports securely.
14. **Deployment:** restart the container, confirm data persists, check logs for secrets and test a backup restore before inviting customers.
