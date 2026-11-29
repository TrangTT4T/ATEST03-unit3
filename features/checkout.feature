@web
Feature: Checkout
  Customers move from the cart through checkout to a completed order.
  The demo shop takes no payment; the customer details are made up per run.

  Background:
    Given a logged-in customer with an empty cart

  Rule: A customer with items in the cart can reach checkout

    @REQ-07 @risk-medium @smoke
    Scenario: Proceeding from the cart reaches the checkout page
      Given the cart contains these products:
        | product             | quantity |
        | Sauce Labs Backpack | 1        |
      When they proceed to checkout
      Then the checkout page is shown

  Rule: The order summary matches the cart and adds the tax

    @REQ-07 @risk-medium @regression
    Scenario: The order summary matches the cart
      Given the cart contains these products:
        | product               | quantity |
        | Sauce Labs Backpack   | 1        |
        | Sauce Labs Bike Light | 1        |
      When they proceed to checkout
      Then the order summary lists the same products and quantities as the cart
      And the item total equals the cart subtotal
      And the tax is 8 percent of the item total
      And the order total equals the item total plus the tax

  Rule: Finishing the order empties the cart

    @REQ-07 @risk-medium @regression
    Scenario: The customer completes an order
      Given the cart contains these products:
        | product           | quantity |
        | Sauce Labs Onesie | 1        |
      When they complete the order
      Then the confirmation "Thank you for your order!" is shown
      And the cart has 0 items in total
