# CPS845 Project 1, topic CM. Not a use case of its own: it shows Check In's
# results to the Coach.
# Decisions (docs/decisions.md): 2026-11-25 "Check In is to the session in
# progress"; 2026-12-02 "Coaches see the team on court".

Feature: Team view

  A Coach chooses Team on the main menu to see who has checked in to the
  session in progress, as six circles in two rows of three, like a
  volleyball side on court. Each Customer checked in to that session fills
  the next circle in the order they checked in, showing the first letter
  of their first name, with their first name below. Empty circles are hollow, and a line reads
  "N of 6 checked in". With more than six Customers checked in, the first
  six fill the circles and the rest are listed as "+N more". A Coach's own
  check-in fills no circle. The session in progress is the one Check In
  uses: from 15 minutes before its start to its end.

  Refresh reloads the screen and Back returns to the main menu. Opening
  the screen records nothing.

  Versions. The app ships as one version: the API and the frontend are
  built into one image, so there is no older client to support.

  Threats. Each class has a tagged scenario below, except denial of
  service.
  Races (@race): a Customer who checks in while the screen is open
  appears on Refresh.
  Replay (@replay): the view is read-only, so opening it again changes
  nothing.
  Denial of service: the view reads one session, and one check-in per
  member per session bounds its size; no scenario.
  Forgery and impersonation (@forgery, @impersonation): only a Coach can
  see the team, and the API returns only first names.

  Background:
    Given "colm@example.com" is a Coach named Colm Coach
    And these confirmed Customers exist:
      | email              | name           |
      | cara@example.com   | Cara Customer  |
      | carl@example.com   | Carl Customer  |
      | cleo@example.com   | Cleo Customer  |
      | dana@example.com   | Dana Player    |
      | eli@example.com    | Eli Player     |
      | fay@example.com    | Fay Player     |
      | gus@example.com    | Gus Player     |
    And a session exists on 2026-12-03 from 18:00 to 19:00
    And the time is 2026-12-03 18:10
    And Colm is signed in

  Scenario: A Coach sees the players checked in to the session in progress
    Given Cara, Carl and Cleo checked in to the 18:00 session
    When Colm opens Team
    Then 3 circles are filled and 3 are hollow
    And he sees "3 of 6 checked in"

  Scenario: Circles fill in the order players checked in
    Given Dana checked in at 17:50 and Cara checked in at 18:02
    When Colm opens Team
    Then the first circle shows "D" with "Dana" below it
    And the second circle shows "C" with "Cara" below it

  Scenario: Six players make a full team
    Given Cara, Carl, Cleo, Dana, Eli and Fay checked in to the 18:00 session
    When Colm opens Team
    Then all 6 circles are filled
    And he sees "6 of 6 checked in"

  Scenario: Players beyond six are listed as more
    Given Cara, Carl, Cleo, Dana, Eli, Fay and Gus checked in to the 18:00 session in that order
    When Colm opens Team
    Then all 6 circles are filled
    And he sees "+1 more: Gus"

  Scenario: A Coach's check-in fills no circle
    Given Colm and Cara checked in to the 18:00 session
    When Colm opens Team
    Then 1 circle is filled
    And he sees "1 of 6 checked in"

  Scenario: Check-ins to another session are not shown
    Given a session existed on 2026-12-02 from 18:00 to 19:00
    And Cara checked in to the 2026-12-02 session
    When Colm opens Team
    Then 0 circles are filled
    And he sees "0 of 6 checked in"

  Scenario: With no session in progress the Coach is told so
    Given the time is 2026-12-03 19:00
    When Colm opens Team
    Then he sees "There is no session in progress right now"
    And no circles are shown

  Scenario: Back returns to the main menu
    Given Colm has Team open
    When he presses Back
    Then he is at the main menu

  @race
  Scenario: A player who checks in while the view is open appears on Refresh
    Given Cara checked in to the 18:00 session
    And Colm has Team open showing "1 of 6 checked in"
    When Carl checks in to the 18:00 session
    And Colm presses Refresh
    Then he sees "2 of 6 checked in"

  @replay
  Scenario: Opening the view records nothing
    Given Cara checked in to the 18:00 session
    When Colm opens Team twice
    Then Cara still has 1 check-in to the 18:00 session
    And nothing else is recorded

  @impersonation
  Scenario: A Customer cannot see the team
    Given Cara is signed in instead
    When she asks the API for the team
    Then the request is refused as forbidden
    And her main menu has no Team card

  @forgery
  Scenario: The Treasurer cannot see the team
    Given "tess@example.com" is the Treasurer, signed in instead
    When she asks the API for the team
    Then the request is refused as forbidden

  @impersonation
  Scenario: The team view reveals only first names
    Given Cara checked in to the 18:00 session
    When Colm asks the API for the team
    Then the response names Cara only as "Cara"
    And it holds no email address, phone number or amount owed
