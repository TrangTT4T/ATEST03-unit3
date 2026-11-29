@web
Feature: Customer login
  Only registered customers who are not locked out reach the shop.
  The accounts come from .env (never from a file in the repository); wrong logins are made up per run.

  Rule: Registered customers log in and out

    @REQ-08 @risk-medium @smoke
    Scenario: A registered customer logs in and sees the products
      When the "standard" customer logs in
      Then the customer is logged in

    @REQ-08 @risk-medium @regression
    Scenario: A logged-in customer logs out
      Given a logged-in customer with an empty cart
      When they log out
      Then the customer is logged out

  Rule: Wrong, incomplete, and locked-out logins are refused with a reason

    @REQ-08 @risk-medium @regression
    Scenario Outline: A login is refused
      When the "<customer>" customer logs in
      Then the customer is not logged in
      And the login error says "<error>"

      Examples:
        | customer       | error                                                                     |
        | locked out     | Epic sadface: Sorry, this user has been locked out.                       |
        | unknown        | Epic sadface: Username and password do not match any user in this service |
        | wrong password | Epic sadface: Username and password do not match any user in this service |
        | no username    | Epic sadface: Username is required                                        |
        | no password    | Epic sadface: Password is required                                        |

  Rule: Shop pages are only for logged-in customers

    @REQ-06 @risk-medium @regression
    Scenario: A visitor who has not logged in is sent to the login page
      When a visitor goes straight to the products page without logging in
      Then the visitor is asked to log in first
