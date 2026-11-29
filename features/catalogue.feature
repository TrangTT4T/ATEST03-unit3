@web
Feature: Product catalogue
  Customers see every product with its details, in the order they choose.
  The expected data is the recorded catalogue (tests/data/catalogue_snapshot.json).

  Background:
    Given a logged-in customer with an empty cart

  Rule: The catalogue shows every product with its price

    @REQ-02 @risk-medium @regression
    Scenario: The catalogue lists every product with its catalogue price
      When the visitor browses the catalogue
      Then every product in the store is listed with its catalogue price

  Rule: Product pages show the catalogue details

    @REQ-02 @risk-medium @regression
    Scenario Outline: Product page matches the catalogue
      Given the visitor is viewing the product "<product>"
      Then the product page shows the name "<product>"
      And the product page price matches the catalogue price
      And the product page description matches the catalogue description

      Examples:
        | product                  |
        | Sauce Labs Backpack      |
        | Sauce Labs Fleece Jacket |
        | Sauce Labs Onesie        |

  Rule: Customers sort the catalogue

    @REQ-01 @risk-medium @regression
    Scenario Outline: The catalogue is sorted in the chosen order
      When the visitor sorts the catalogue by "<order>"
      Then the products are listed in that order

      Examples:
        | order               |
        | Name (A to Z)       |
        | Name (Z to A)       |
        | Price (low to high) |
        | Price (high to low) |
