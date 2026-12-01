# CM: demo mode with one-click sign-in.
# Decision: docs/decisions.md, 2026-11-30, "Demo mode with one-click sign-in".

Feature: Demo mode

  Started with CM_DEMO=1, the app seeds sample accounts and data into an
  empty database and the sign-in screen offers one-click sign-in as each
  of them. Without the flag, none of this exists.

  Versions. The app ships as one version: the API and the frontend are
  built into one image, so there is no older client to support.

  Threats. Each class has a tagged scenario below, except denial of
  service.
  Races (@race): two servers starting on one empty database seed once.
  Replay (@replay): starting again in demo mode adds nothing twice.
  Denial of service: seeding runs once, at start-up, into an empty database
  only; no scenario.
  Forgery and impersonation (@forgery, @impersonation): demo mode is off
  unless the operator sets CM_DEMO=1, never seeds over real data, and its
  buttons sign in through the normal sign-in, so there is no second way in.

  Scenario: Demo mode seeds an empty database
    Given the database is empty
    When the server starts with CM_DEMO=1
    Then there is a confirmed Treasurer, two confirmed Coaches and three confirmed Customers
    And there is a session in progress, two past sessions with unpaid check-ins, and two future sessions

  @forgery
  Scenario: Demo mode leaves an existing database alone
    Given the database already has a profile
    When the server starts with CM_DEMO=1
    Then no profile, session or check-in is added
    And the server log says seeding was skipped

  @race
  Scenario: Two servers starting on one empty database seed once
    Given the database is empty
    When two servers start with CM_DEMO=1 at the same moment
    Then there is exactly one Treasurer, two Coaches and three Customers

  @replay
  Scenario: Starting again in demo mode adds nothing twice
    Given the server started once with CM_DEMO=1
    When it starts again with CM_DEMO=1
    Then there is still exactly one Treasurer and three Customers

  Scenario: The sign-in screen offers each demo account
    Given the server runs with CM_DEMO=1
    When a visitor opens the sign-in screen
    Then there is a "Sign in as" button for each demo account, naming its role

  @impersonation
  Scenario: A demo button signs in through the normal sign-in
    Given the server runs with CM_DEMO=1
    When a visitor presses "Sign in as" for the Treasurer
    Then the app signs in with that account's email address and the demo password
    And the visitor sees the Treasurer's screen

  @forgery
  Scenario: Without demo mode there are no demo accounts
    Given the server runs without CM_DEMO
    When a client asks for the demo accounts
    Then the answer is 404
    And the sign-in screen shows no "Sign in as" buttons
    And the database is not seeded
