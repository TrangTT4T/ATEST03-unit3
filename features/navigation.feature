@web
Feature: Side menu and unknown addresses
  The side menu resets the shop and links to Sauce Labs; unknown addresses are answered as missing.

  Rule: The side menu works on every page

    @REQ-09 @risk-low @regression
    Scenario: Reset App State empties the cart
      Given a logged-in customer with an empty cart
      And the cart contains these products:
        | product             | quantity |
        | Sauce Labs Backpack | 1        |
      When they reset the app state
      Then the cart has 0 items in total

    @REQ-09 @risk-low @regression
    Scenario: The About link leads to the Sauce Labs website
      Given a logged-in customer with an empty cart
      When the visitor looks at "About" in the side menu
      Then the link leads to the Sauce Labs website

  Rule: Unknown addresses are handled

    @REQ-09 @risk-low @regression
    Scenario: An unknown address is answered as not found
      When the visitor opens an address that does not exist
      Then the visitor sees the not-found page
