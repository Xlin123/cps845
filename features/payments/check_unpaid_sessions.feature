# CPS845 Project 1, topic CM. Use case: Check Unpaid Sessions (actor
# Customer). Decisions (docs/decisions.md, 2026-11-25): "Customers pay in
# the app"; "Sign-in, field rules, bounds and sending" items 5 (money) and 6
# (stale totals).

Feature: Check Unpaid Sessions

  A Customer chooses Unpaid Sessions on the main menu and sees each session
  they checked in to and have not paid for, with its date and cost, and the
  total they owe. With nothing owed, they see a message saying so and go
  back to the main menu.

  The summary has a Pay button. Paying is simulated, with no card: it
  settles every unpaid session in the summary and adds the total to the
  club's funds, in one transaction. The pay request carries the total the
  Customer saw; if what they owe has changed since, nothing is paid and the
  summary is shown again. Amounts are whole cents, in dollars.

  Versions. The app ships as one version: the API and the frontend are
  built into one image, so there is no older client to support.

  Threats. Each class has a tagged scenario below, except denial of
  service.
  Races (@race): a check-in between viewing the summary and pressing Pay
  stops the payment, so the Customer never pays a total they did not see.
  Replay (@replay): a pay request sent again finds nothing owed and adds
  nothing to the club's funds.
  Denial of service: a Customer owes for at most one check-in per session,
  so the summary grows only as sessions are held; no scenario.
  Forgery and impersonation (@forgery, @impersonation): a Customer sees and
  pays only what they owe, and only a Customer can pay.

  Background:
    Given "cara@example.com" is a confirmed Customer named Cara
    And "carl@example.com" is a confirmed Customer named Carl
    And the club's funds are 100.00
    And the time is 2026-12-10 09:00

  Scenario: A Customer sees each unpaid session and the total owed
    Given Cara checked in to the 2026-12-03 session at 15.00 and the 2026-12-05 session at 20.00
    And Cara is signed in
    When she opens Unpaid Sessions
    Then she sees the 2026-12-03 session at 15.00 and the 2026-12-05 session at 20.00
    And she sees a total owed of 35.00

  Scenario: A Customer with nothing owed is told so and returned to the main menu
    Given Cara owes nothing
    And Cara is signed in
    When she opens Unpaid Sessions
    Then she sees "You have no unpaid sessions"
    And she is back at the main menu

  Scenario: Paying settles every unpaid session and adds to the club's funds
    Given Cara checked in to the 2026-12-03 session at 15.00 and the 2026-12-05 session at 20.00
    And Cara is signed in and viewing Unpaid Sessions
    When she presses Pay
    Then she owes nothing
    And the club's funds are 135.00
    And a payment of 35.00 by Cara is recorded

  @race
  Scenario: A check-in after viewing the summary stops the payment
    Given Cara checked in to the 2026-12-03 session at 15.00
    And Cara is signed in and viewing Unpaid Sessions with a total of 15.00
    And Cara then checks in to the 2026-12-10 session at 20.00 from another device
    When she presses Pay
    Then she sees "What you owe has changed" and a total owed of 35.00
    And the club's funds are 100.00

  @replay
  Scenario: A pay request sent again adds nothing
    Given Cara checked in to the 2026-12-03 session at 15.00
    And Cara paid 15.00
    When the same pay request is sent again
    Then she sees "You have no unpaid sessions"
    And the club's funds are 115.00

  @impersonation
  Scenario: A Customer sees only their own unpaid sessions
    Given Carl checked in to the 2026-12-03 session at 15.00
    And Cara owes nothing
    And Cara is signed in
    When she sends a request for the unpaid sessions of Carl
    Then she sees "You have no unpaid sessions"

  @impersonation
  Scenario: A Customer cannot pay what another Customer owes
    Given Carl checked in to the 2026-12-03 session at 15.00
    And Cara is signed in
    When she sends a pay request that names Carl
    Then Carl still owes 15.00
    And the club's funds are 100.00

  @forgery
  Scenario: A Coach cannot pay
    Given "colm@example.com" is a Coach named Colm and is signed in
    When he sends a pay request
    Then it is refused as not permitted
