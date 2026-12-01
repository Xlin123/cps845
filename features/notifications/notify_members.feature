# CPS845 Project 1, topic CM. Use case: Notify Members (actors Treasurer,
# Coach). Decisions (docs/decisions.md, 2026-11-25): "Roles and accounts",
# "Session notices are queued, and Coaches send them"; "Sign-in, field
# rules, bounds and sending" item 8 (sending session notices).

Feature: Notify Members

  A signed-in member chooses Notify Members on the main menu and sees three
  options:
  a. Send email warnings about sessions unpaid for (Treasurer), which opens
     Sessions not paid.
  b. Send email notifications about sessions created (Coach).
  c. Send email notifications about sessions deleted (Coach).
  Choosing an option the member's role does not allow shows "You do not
  have permission to do that" and asks them to choose again. The server
  checks the role on every request, whatever the menu shows.

  Options b and c send the queued notices of that kind. Each confirmed
  Customer gets one email listing every queued notice of that kind; pending
  profiles get none. The queue is read and emptied in one transaction, so a
  notice queued during a send waits for the next one. With nothing queued,
  the Coach sees "There are no notices to send". Emails go to the outbox
  table and the server log.

  Versions. The app ships as one version: the API and the frontend are
  built into one image, so there is no older client to support.

  Threats. Each class has a tagged scenario below.
  Races (@race): a notice queued while a send is under way is sent by the
  next send, never lost and never sent twice.
  Replay (@replay): a send request sent again finds the queue empty.
  Denial of service (@dos): each Customer gets one email per send however
  long the queue is.
  Forgery and impersonation (@forgery, @impersonation): a role's options are
  enforced on the server; a Customer can send nothing.

  Background:
    Given "tess@example.com" is the Treasurer named Tess
    And "colm@example.com" is a Coach named Colm
    And "cara@example.com" is a confirmed Customer named Cara
    And "carl@example.com" is a confirmed Customer named Carl
    And "pat@example.com" signed up and has not confirmed
    And the time is 2026-12-01 09:00

  Scenario: Notify Members shows the three options
    Given Colm is signed in
    When he opens Notify Members
    Then he sees the options a, b and c

  Scenario: A Coach sends the queued session-created notices
    Given session-created notices are queued for the sessions on 2026-12-03 and 2026-12-05
    And Colm is signed in
    When he chooses "Send email notifications about sessions created"
    Then the outbox holds one email to "cara@example.com" listing the sessions on 2026-12-03 and 2026-12-05
    And the outbox holds one email to "carl@example.com" listing the same sessions
    And the outbox holds no email to "pat@example.com"
    And no session-created notice is queued

  Scenario: A Coach sends the queued session-deleted notices
    Given a session-deleted notice is queued for the session on 2026-12-03
    And Colm is signed in
    When he chooses "Send email notifications about sessions deleted"
    Then the outbox holds one email to "cara@example.com" saying the 2026-12-03 session is cancelled
    And no session-deleted notice is queued

  Scenario: Sending with nothing queued says so
    Given no session-created notice is queued
    And Colm is signed in
    When he chooses "Send email notifications about sessions created"
    Then he sees "There are no notices to send"
    And nothing is added to the outbox

  Scenario: The Treasurer's option opens Sessions not paid
    Given Cara owes 15.00
    And Tess is signed in
    When she chooses "Send email warnings about sessions unpaid for"
    Then she sees the unpaid list

  Scenario Outline: An option the role does not allow asks the member to choose again
    Given <member> is signed in
    When they choose "<option>"
    Then they see "You do not have permission to do that"
    And they are asked to choose another option
    And nothing is added to the outbox

    Examples:
      | member | option                                            |
      | Colm   | Send email warnings about sessions unpaid for     |
      | Tess   | Send email notifications about sessions created   |
      | Tess   | Send email notifications about sessions deleted   |
      | Cara   | Send email warnings about sessions unpaid for     |
      | Cara   | Send email notifications about sessions created   |
      | Cara   | Send email notifications about sessions deleted   |

  @race
  Scenario: A notice queued during a send waits for the next send
    Given a session-created notice is queued for the session on 2026-12-03
    And Colm is signed in
    When a session on 2026-12-05 is created while his send is under way
    Then the emails from this send list only the 2026-12-03 session
    And a session-created notice for the 2026-12-05 session is still queued

  @replay
  Scenario: A send request sent again sends nothing more
    Given Colm sent the queued session-created notices
    When the same send request is sent again
    Then he sees "There are no notices to send"
    And nothing more is added to the outbox

  @dos
  Scenario: Each Customer gets one email per send however long the queue is
    Given session-created notices are queued for 50 sessions
    And Colm is signed in
    When he chooses "Send email notifications about sessions created"
    Then the outbox holds exactly one email to "cara@example.com" listing 50 sessions

  @forgery
  Scenario: A Customer's direct request to send notices is refused
    Given a session-created notice is queued for the session on 2026-12-03
    And Cara is signed in
    When she sends a request to send the session-created notices
    Then it is refused as not permitted
    And the session-created notice for 2026-12-03 is still queued
