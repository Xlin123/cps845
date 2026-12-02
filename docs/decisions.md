# Decisions

## 2026-11-25: Stack and mail handling (human)

- Frontend: React with TypeScript, built by Vite.
- Backend: FastAPI (Python), managed with `uv`.
- Storage: SQLite, accessed through SQLAlchemy. SQLAlchemy gives typed
  models and migrations-friendly schema definitions over the stdlib
  `sqlite3` module, at the cost of one extra dependency, which is a
  reasonable trade for a project with several related tables (profiles,
  sessions, payments, notifications).
- Packaging: one Docker image. A multi-stage build compiles the frontend,
  then copies the static output into a slim Python image that serves both
  the API (under `/api`) and the built frontend (at `/`).
- Emails (profile confirmation, session and payment notices) are written to
  a local outbox table and the server log instead of being sent, so the
  project runs with no mail service.

## 2026-11-25: Roles and accounts

Context: Create Profile lists Customer and Coach as actors. If anyone could
sign up as a Coach, anyone could create and delete sessions. Notify Members
needs to know each user's permissions.

Decision (human): Create Profile makes a Customer's profile. A visitor who
enters the club's coach code, set on the server, gets a Coach's profile.
One Treasurer is created on the server with a command. Each profile has
exactly one role.

Consequences: with no coach code set, no Coach profile can be created. The
role comes from the coach code, never from the request. The Treasurer
cannot be created or promoted to from the app.

## 2026-11-25: Customers pay in the app

Context: no use case says how a session gets paid, yet Club Finances shows
the funds the club has accumulated and Check Unpaid Sessions shows the
money owed.

Decision (human): Check Unpaid Sessions has a Pay button. It settles every
unpaid session the Customer owes for (simulated: no card) and adds the
amount to the club's funds.

Consequences: the club's funds are the sum of payments less the sum of
withdrawals. A Customer's balance in Club Finances is what they owe.

## 2026-11-25: Check In is to the session in progress

Context: Check In is one button, but Check Unpaid Sessions lists dated,
priced sessions, so a check-in must belong to a session.

Decision (human): a check-in is to the session in progress, from 15
minutes before its start to its end. With no session in that window, the
check-in is refused with a message.

Consequences: a Customer's check-in makes them owe that session's price. A
Coach's check-in is recorded and costs nothing. One check-in per member per
session.

## 2026-11-25: Session collisions and overwrite

Context: Session Created re-prompts on a collision to overwrite or cancel,
without saying what collides or what overwrite does.

Decision (human): sessions have a start and a length. Any overlap with
another session that has not ended collides, as the club has one venue.
Overwrite deletes the colliding sessions exactly as Session Deleted does,
then creates the new one, in one transaction.

Consequences: sessions that only touch (one ends as the next starts) do
not collide. Overwrite is offered only when every colliding session is a
future one (see "Coaches change only future sessions").

## 2026-11-25: Coaches set each session's price and length

Decision (human): Create Session asks for the date, start time, length
(default 60 minutes) and price.

Consequences: "cost per class" in Check Unpaid Sessions can differ between
sessions. A check-in owes the price of its session.

## 2026-11-25: Session notices are queued, and Coaches send them

Context: Session Created "updates a queue of notifications", and Notify
Members has the Coach send notices about sessions created and deleted.

Decision (human): creating or deleting a session queues a notice. A Coach
sends the queue from Notify Members. Deleting a session whose
session-created notice has not been sent drops that notice and queues no
session-deleted notice, as no one heard of the session.

Consequences: Notify Members options b and c send whatever is queued; an
empty queue sends nothing.

## 2026-11-25: Coaches change only future sessions

Decision (human): a Coach can delete or overwrite only sessions that have
not started. Past and in-progress sessions carry check-ins and money owed,
so they stay.

## 2026-11-25: Coaches share one calendar

Decision (human): any Coach can delete or overwrite any Coach's session.
Each change is recorded against the Coach who made it.

Consequences: a session records the Coach who created it; a deleted
session leaves a log entry naming the Coach who deleted it and when.

## 2026-11-25: Sign-in, field rules, bounds and sending

Context: the use cases leave these open. The architect recommended each;
the feature files in `features/` follow them.

Decision (human, by approving the feature files): as follows.

1. Signing in. Email address and password. A signed-in session is a random
   256-bit token in an HttpOnly, SameSite=Strict cookie (Secure when served
   over HTTPS), stored only as its SHA-256 hash, and ends at sign-out or 7
   days after sign-in. Passwords are hashed with the standard library's
   `hashlib.scrypt` (n=2^14, r=8, p=1, a 16-byte random salt per password,
   64-byte output) and compared in constant time. Touches cryptography:
   needs human review.
2. Profile fields. Name 1 to 100 characters. Email address at most 254
   characters, one "@" with text either side and a dot after it, compared
   without regard to case. Phone number 7 to 15 digits, with optional
   spaces, hyphens, brackets and a leading "+". Password 12 to 128
   characters, no other rule (NIST SP 800-63B).
3. Confirmation links. A random 256-bit token, stored hashed, valid once,
   for 4 days. Pending profiles more than 4 days old are deleted at start-up
   and every hour after; a link is refused after 4 days even before the
   sweep runs. A sign-up with an address that already has a profile,
   pending or confirmed, gets the same answer as any sign-up and changes
   nothing, so sign-up does not reveal who is a member.
4. Throttling. A client address with 10 failed sign-ins, or 10 wrong coach
   codes, in 15 minutes is refused further attempts of that kind until the
   15 minutes pass. Per address rather than per email address, so no one can
   lock a member out by guessing at their address.
5. Money and bounds. Amounts are whole cents in Canadian dollars. A price is
   0.00 to 1,000.00. A length is 15 to 480 minutes. A session starts in the
   future and within 365 days. A withdrawal is more than 0.00 and at most the
   club's funds.
6. Stale totals. Pay sends the total the Customer saw, and Lower funds sends
   the funds the Treasurer saw. If the figure has changed, the request is
   refused and the screen refreshed. This also stops a resent request from
   paying or withdrawing twice.
7. Warnings for unpaid sessions. One email per Customer, with the amount
   owed when it is sent. A Customer warned in the last 24 hours is skipped
   and shown as skipped.
8. Sending session notices. Each confirmed Customer gets one email listing
   every queued notice of the kind chosen; pending profiles get none. The
   queue is read and emptied in one transaction, so a notice queued during a
   send waits for the next one.
9. Deleting sessions. Deleting is all or nothing: if any selected session
   has started or no longer exists when the Coach confirms, nothing is
   deleted and the Coach is told which. At most 100 sessions per delete.

## 2026-11-30: Demo mode with one-click sign-in (human)

Context: trying the app means signing up, reading a confirmation link from
the server log, creating the Treasurer from the command line, and creating
sessions before anyone can check in. That is too slow for a demo or a
marker.

Options considered:
- A: a demo mode, off by default, that seeds sample accounts and data and
  shows sign-in buttons. (Chosen.)
- B: buttons that only type the details in. Rejected: same accounts and
  flag needed, one more click.
- C: always seed and show the buttons. Rejected: anyone running the image
  could sign in as the Treasurer with a published password.

Decision: starting the server with `CM_DEMO=1` turns demo mode on.

1. Seeding. At start-up, into an empty database only, the server creates
   a Treasurer, two Coaches and three Customers, all confirmed, with one
   shared demo password; a session in progress, two past sessions with
   unpaid check-ins, and two future sessions. A database that already has
   any profile is left untouched, and the server logs that it skipped
   seeding.
2. Sign-in. `GET /api/demo/accounts` lists the demo accounts (role, name,
   email) and the demo password. The sign-in screen shows one "Sign in as"
   button per account, which signs in through the normal sign-in, so there
   is no second way in.
3. Off by default. Without `CM_DEMO=1`, nothing is seeded,
   `GET /api/demo/accounts` answers 404 and no buttons are shown.

Consequences: demo accounts use `example.com` addresses, which cannot
receive mail. The demo password is public by design; demo mode is for
local runs only, and the README says so.

## 2026-11-30: The app's look (human)

Context: the frontend still uses the Vite starter stylesheet.

Decision: a clean club dashboard in plain CSS, with no new dependency: a
top bar with the club name, the signed-in member's name and role, and Sign
out; each role's menu as a grid of cards; one style for forms, tables,
buttons, messages and errors; one calm accent colour; light and dark
themes; readable on a phone.

Consequences: screens keep their behaviour and their tests; only markup
classes and styles change. Screens added later use the same classes.

## 2026-12-02: The club is Volleyball Club (human)

Context: the app calls itself "CM club", after the course's topic code. The
project is presented as a recreational volleyball club, so the name people
see should say that.

Options considered:
- A: rename what people see: the top bar and sign-in heading, the browser
  tab title, the API title, and the README heading. (Chosen.)
- B: also rename the internal `cm` names: the `CM_*` settings, the `cm`
  command, the container user and the image tag. Rejected for now: it
  changes how the app is run, breaks the README and demo commands people
  already use, and is a refactor with its own purpose, so it would be a
  pull request of its own.

Decision: the app is "Volleyball Club".

1. Every "CM club" heading in the frontend reads "Volleyball Club".
2. The browser tab title is "Volleyball Club".
3. The API title is "Volleyball Club API", and the backend package
   description names the club.
4. The README heading reads "Volleyball Club: membership management
   for a recreational volleyball club", and says once that this is the
   course's CM topic.

Consequences: `CM_DB_PATH`, `CM_COACH_CODE`, `CM_DEMO`, the `cm` command,
the `cm` container user and the `cps845-cm` image tag stay as they are.
Comments that name the course topic ("topic CM") in feature files and
`docs/user-stories.md` stay, since they cite the course. Email subjects do
not name the club today and are unchanged.

## 2026-12-02: Coaches see the team on court (human)

Context: a Coach has no way to see who has turned up to a practice. A
volleyball side is six players, so a Coach wants to see at a glance
whether the session in progress has a full team.

Options considered:
- Which session: A, the session in progress, as Check In uses (chosen);
  B, a picker of any session. Rejected: B needs a session list screen and
  is a second purpose.
- More than six players: A, no cap; six circles fill and the rest are
  listed as "+N more" (chosen); B, Check In refuses a seventh player.
  Rejected: B changes Check In's behaviour and its feature.
- Who fills a circle: A, Customers only (chosen); B, Customers and
  Coaches. Rejected: a Coach is not one of the six players.
- Updating: A, a Refresh button (chosen); B, polling. Rejected: polling
  adds load and timing to test for little gain.

Decision: the Coach's main menu has a Team card. It opens a screen that
shows the session in progress as six circles in two rows of three, front
row and back row.

1. Each Customer checked in to the session in progress fills the next
   circle, in the order they checked in, with the first letter of their
   first name in it, and their first name below it. Empty circles are hollow. A line reads
   "N of 6 checked in".
2. With more than six Customers checked in, all six circles are filled
   by the first six, and a line lists the rest as "+N more: names".
3. A Coach's check-in does not fill a circle.
4. With no session in progress, the screen says "There is no session in
   progress right now".
5. Refresh reloads the screen. Back returns to the main menu.
6. Only a Coach can open it, in the frontend and in the API. The API
   returns the session's start and end and the checked-in Customers'
   first names in check-in order, and nothing else about them.

Consequences: Check In is unchanged, and so is every other screen. The
new endpoint is read-only, so opening the screen records nothing.
