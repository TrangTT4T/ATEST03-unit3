@web
Feature: Shopping cart
  Customers collect products in a cart before checkout.
  Swag Labs holds at most one of each product: quantities on the web are always 1.

  Background:
    Given a logged-in customer with an empty cart

  Rule: Added products appear in the cart with a correct subtotal

    @REQ-03 @REQ-04 @risk-high @smoke
    Scenario: Adding a product puts it in the cart
      Given the visitor is viewing the product "Sauce Labs Backpack"
      When they add the product to the cart
      Then the cart contains 1 "Sauce Labs Backpack"
      And the cart subtotal equals the product price times 1

    @REQ-03 @REQ-04 @risk-high @regression
    Scenario Outline: Any product can be added from its product page
      Given the visitor is viewing the product "<product>"
      When they add the product to the cart
      Then the cart contains 1 "<product>"
      And the cart subtotal equals the product price times 1

      Examples:
        | product                           |
        | Sauce Labs Bike Light             |
        | Test.allTheThings() T-Shirt (Red) |

  Rule: Several products can be added

    @REQ-04 @risk-high @regression
    Scenario: Cart with several products
      When they add these products to the cart:
        | product                  | quantity |
        | Sauce Labs Backpack      | 1        |
        | Sauce Labs Bolt T-Shirt  | 1        |
        | Sauce Labs Fleece Jacket | 1        |
      Then the cart has 3 items in total
      And the cart subtotal equals the catalogue prices added up

  Rule: Removing a product keeps the others

    @REQ-05 @risk-high @regression
    Scenario: Removing one product keeps the others
      Given the cart contains these products:
        | product               | quantity |
        | Sauce Labs Backpack   | 1        |
        | Sauce Labs Bike Light | 1        |
      When they remove "Sauce Labs Backpack" from the cart
      Then the cart contains 0 "Sauce Labs Backpack"
      And the cart contains 1 "Sauce Labs Bike Light"
      And the cart has 1 items in total
