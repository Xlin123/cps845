# CPS845 Project 1, topic CM. Use case: Sessions not paid (actor Treasurer),
# reached from Notify Members option a. Decisions (docs/decisions.md):
# "Customers pay in the app" (2026-11-25); open question 7 (warnings for
# unpaid sessions).

Feature: Sessions not paid

  The Treasurer chooses "Send email warnings about sessions unpaid for" in
  Notify Members and sees each Customer who owes money, with what they owe,
  and two buttons: Send Warnings (the use case's button A) and Back (button
  B). With no Customer owing, the Treasurer sees a message saying so and
  goes back to Notify Members.

  Send Warnings writes one email to each listed Customer, at the address on
  their profile, stating what they owe when it is sent. A Customer warned in
  the last 24 hours is skipped and shown as skipped, and a Customer who has
  paid since the list was shown gets no warning. Emails go to the outbox
  table and the server log.

  Versions. The app ships as one version: the API and the frontend are
  built into one image, so there is no older client to support.

  Threats. Each class has a tagged scenario below.
  Races (@race): a Customer who pays between the list and Send Warnings is
  not warned, as amounts are read when the warnings are sent.
  Replay (@replay): Send Warnings sent again within 24 hours skips everyone
  just warned.
  Denial of service (@dos): one warning per Customer per 24 hours, so
  pressing Send Warnings repeatedly cannot flood a member's inbox.
  Forgery and impersonation (@forgery, @impersonation): only the Treasurer
  can send warnings, and each goes only to the address on the Customer's
  profile.

  Background:
    Given "tess@example.com" is the Treasurer named Tess
    And "cara@example.com" is a confirmed Customer named Cara who owes 35.00
    And "carl@example.com" is a confirmed Customer named Carl who owes 15.00
    And "cleo@example.com" is a confirmed Customer named Cleo who owes nothing
    And the time is 2026-12-10 09:00
    And Tess is signed in

  Scenario: The Treasurer sees each Customer who owes money
    When Tess chooses "Send email warnings about sessions unpaid for"
    Then she sees Cara owing 35.00 and Carl owing 15.00
    And Cleo is not listed
    And she sees the buttons Send Warnings and Back

  Scenario: Send Warnings emails each Customer what they owe
    Given Tess is viewing the unpaid list
    When she presses Send Warnings
    Then the outbox holds a warning to "cara@example.com" stating 35.00
    And the outbox holds a warning to "carl@example.com" stating 15.00
    And the outbox holds no email to "cleo@example.com"

  Scenario: Back returns to Notify Members and sends nothing
    Given Tess is viewing the unpaid list
    When she presses Back
    Then she is back at Notify Members
    And no warning is added to the outbox

  Scenario: With no Customer owing, the Treasurer is told so and returned
    Given no Customer owes money
    When Tess chooses "Send email warnings about sessions unpaid for"
    Then she sees "No members have unpaid sessions"
    And she is back at Notify Members

  @race
  Scenario: A Customer who pays after the list is shown gets no warning
    Given Tess is viewing the unpaid list
    And Carl then pays 15.00
    When she presses Send Warnings
    Then the outbox holds a warning to "cara@example.com"
    And the outbox holds no email to "carl@example.com"

  @replay
  Scenario: Sending warnings again within 24 hours skips those just warned
    Given Tess sent warnings to Cara and Carl at 2026-12-10 09:00
    When she presses Send Warnings again at 2026-12-10 15:00
    Then Cara and Carl are shown as skipped
    And no further warning is added to the outbox

  @dos
  Scenario: A Customer can be warned again after 24 hours
    Given Tess sent a warning to Cara at 2026-12-10 09:00
    When she presses Send Warnings at 2026-12-11 09:01
    Then the outbox holds a second warning to "cara@example.com"

  @forgery
  Scenario: A Coach cannot send warnings
    Given "colm@example.com" is a Coach named Colm and is signed in
    When he sends a request to send unpaid warnings
    Then it is refused as not permitted
    And no warning is added to the outbox

  @impersonation
  Scenario: Warnings go only to the address on the Customer's profile
    When Tess sends a warnings request that names "mallory@example.com" as Cara's address
    Then the outbox holds a warning to "cara@example.com"
    And the outbox holds no email to "mallory@example.com"
