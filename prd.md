# Budgeter - Product Requirements Document (PRD)

## Description
It takes too long to manually process all credit card and bank statements. Some banks don't even offer an option to download transactions as a .csv file to import into excel! Managing personal finance should not be that difficult. There should be an app that provides a one-stop shop that the user can just import all financial statements, gather insights into earning and spending habits, and budget in one place. This is the vision for Budgeter - a personal finance app.

## User Problem

Consider the case of Kyle and Anh. They are married, they have two incomes, they each have their own set of credit cards (even though they are working on consolidating finances). At the end of every month, Anh wants to prepare a monthly spending report to keep track of their personal finances, and asks Kyle to download all bank and credit card statements. He did, but then all these PDFs are annoying to parse. Some banks like Chase do offer exporting bank statements as .csv, but other banks only provide you a PDF statement. So every end of month Anh would have to spend a Sunday morning manually extracting all transactions from PDF and put them in an excel sheet, manually make sure the debit and credit side of the transactions match up. This exercise takes up hours - what a pain!

Or consider the case of Jack, the tech bro. He pulls in $20000 every month after taxes but then he spends $15000 every month. He wants to know why he feels broke all the time. He goes into his bank statement and sees a thousand transactions every month - a lot of eating out, a lot of purchases on Amazon, flight ticket to Tokyo, rent is $4600... He feels overwhelmed and just decided that money is going to be a 'future Jack problem', so he gave up on the introspection. 

No matter the case of the married couple of Kyle and Anh, or Jack the tech bro - a lot of the pain points in managing their personal finance is manging their financial data. Statements everywhere, and some statements are in .csv (nice), and some statements are in .pdf (bad). In both of their user journeys, an app that parses all their financial statements (regardless of formats), and allows quick summary such as monthly spend vs. monthly income, would already help both of these users a lot in their personal finance journey.

## Product Goal
Budgeter aims to help simplify the parsing and processing of messy financial statements, so we get a nice and clean personal finance report in one click. 

## Planned Features

### Financial statement parser
The first step in building Budgeter is to build its document parsing capability. The feature must be able to read through popular statement formats such as .csv or .pdf. It should be able to understand debit and credit correctly. This is what done looks like:

1. The user imports a/ a bunch of bank statements. The parser must be able to identify all income transactions, and successfully identify the name of the payee, and the amount credited to the user's bank account.
2. From the imported bank statements, the parser can identify all authorized debit transactions to the user's bank account, identify the name of the merchant, and the amount debited from the user's bank account.
3. The user imports a/ a bunch of credit card statements. The parser must be able to identify all expense transactions, all return transactions, and successfully identify the name of the merchant, and the amount charged to the user's credit card account.
4. The parser then dumps all such information into a single file (.csv to start). Each of the debit side and credit side in the bank statement transactions and the credit card transactions must match.

### Simple personal finance analytics dashboard
The second phase of this product is to create an analytics dashboard based on the parsed personal finance data. This feature takes the parsed data, and can generate simple insights such as monthly income compared to monthly spend. It should also be able to support some form of feature engineering, such as identifying the transaction type (e.g. utilities, groceries, eating out, travel, etc.) through the merchant's name/ merchant code, and generate monthly spending habit breakdown insights. This is what done looks like:

1. The app can generate a monthly break down of total income
2. The app can generate a monthly break down of total expenses
3. The app can generate identify the spending category of an expense, and generate monthly break down by spending category
