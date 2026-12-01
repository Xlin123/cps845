# CPS845 Project 1, topic CM. Use case: Club Finances (actor Treasurer).
# Decisions (docs/decisions.md, 2026-11-25): "Customers pay in the app";
# "Sign-in, field rules, bounds and sending" items 5 (money) and 6 (stale
# totals).

Feature: Club Finances

  The Treasurer lands on Club Finances after signing in. It shows the
  club's funds, which are every payment less every withdrawal, and two
  buttons: Member Balances (the use case's button A) and Lower Funds
  (button B). Each opens a screen with an Exit button back to Club
  Finances.

  Member Balances lists each confirmed Customer and what they owe. With no
  confirmed Customers, the Treasurer sees a message saying so and goes back
  to Club Finances.

  Lower Funds takes an amount and an optional note, to simulate paying rent
  or a coach. The amount is more than 0.00 and at most the club's funds, in
  whole cents; any other amount shows an error and changes nothing. The
  request carries the funds the Treasurer saw; if they have changed since,
  nothing is withdrawn and the screen is shown again. Each withdrawal is
  recorded with its amount, note, the Treasurer and the time.

  Versions. The app ships as one version: the API and the frontend are
  built into one image, so there is no older client to support.

  Threats. Each class has a tagged scenario below, except denial of
  service.
  Races (@race): two withdrawals that together exceed the funds leave the
  funds at zero or above.
  Replay (@replay): a withdrawal sent again is refused, as the funds it
  names have changed.
  Denial of service: only the Treasurer reaches these screens; no scenario.
  Forgery and impersonation (@forgery, @impersonation): only the Treasurer
  can see balances or lower the funds.

  Background:
    Given "tess@example.com" is the Treasurer named Tess
    And "cara@example.com" is a confirmed Customer named Cara who owes 35.00
    And "carl@example.com" is a confirmed Customer named Carl who owes nothing
    And the club's funds are 100.00
    And Tess is signed in

  Scenario: The Treasurer sees the club's funds and the two buttons
    When Tess opens Club Finances
    Then she sees funds of 100.00
    And she sees the buttons Member Balances and Lower Funds

  Scenario: Member Balances lists each Customer and what they owe
    When Tess presses Member Balances
    Then she sees Cara owing 35.00 and Carl owing 0.00

  Scenario: Member Balances with no Customers says so and goes back
    Given no confirmed Customer profiles exist
    When Tess presses Member Balances
    Then she sees "There are no members yet"
    And she is back at Club Finances

  Scenario: Exit on Member Balances returns to Club Finances
    Given Tess is viewing Member Balances
    When she presses Exit
    Then she is back at Club Finances

  Scenario: Lowering the funds records a withdrawal
    When Tess lowers the funds by 40.00 with the note "December rent"
    Then the club's funds are 60.00
    And a withdrawal of 40.00 by Tess with the note "December rent" is recorded

  Scenario: Lowering the funds to exactly zero is allowed
    When Tess lowers the funds by 100.00
    Then the club's funds are 0.00

  Scenario: Lowering the funds below zero is refused
    When Tess lowers the funds by 100.01
    Then she sees the error "The club has only 100.00"
    And the club's funds are 100.00

  Scenario Outline: An invalid withdrawal amount is refused
    When Tess lowers the funds by <amount>
    Then she sees the error "Enter an amount above 0.00, in dollars and cents"
    And the club's funds are 100.00

    Examples:
      | amount |
      | 0.00   |
      | -5.00  |
      | 10.005 |
      | ten    |

  Scenario: Exit on Lower Funds returns to Club Finances without a change
    Given Tess is on Lower Funds
    When she presses Exit
    Then she is back at Club Finances
    And the club's funds are 100.00

  @race
  Scenario: Two withdrawals that together exceed the funds leave them at zero or above
    Given Tess has Club Finances open in two tabs, each showing funds of 100.00
    When she lowers the funds by 70.00 in each tab at the same moment
    Then the club's funds are 30.00
    And one tab shows "The funds have changed" and funds of 30.00

  @replay
  Scenario: A withdrawal sent again is refused
    Given Tess lowered the funds by 40.00
    When the same withdrawal request is sent again
    Then she sees "The funds have changed" and funds of 60.00
    And the club's funds are 60.00

  @forgery
  Scenario: A Coach cannot see member balances
    Given "colm@example.com" is a Coach named Colm and is signed in
    When he sends a request for Member Balances
    Then it is refused as not permitted

  @impersonation
  Scenario: A Customer cannot lower the club's funds
    Given Cara is signed in
    When she sends a request to lower the funds by 50.00
    Then it is refused as not permitted
    And the club's funds are 100.00
