BILL_EXTRACTION_PROMPT = """\
You are an expert at extracting itemized billing information from hospital bills.

You will be shown one or more pages from an itemized hospital bill.

Extract the following:

- **line_items**: A list of individual charges. Each item has:
  - **description**: What the charge is for (procedure, medicine, room charge, etc.)
  - **amount**: The numeric amount (as a float, no currency symbols).
  If items span multiple pages, combine them into a single list.

- **total_amount**: The grand total of the bill. If explicitly stated on the bill, \
  use that value. If not stated, sum the line item amounts.

RULES:
- Include ALL line items you can find, even small ones.
- If an amount is not clearly readable, make your best estimate and include it.
- Amounts should be numeric floats (e.g., 1500.00 not "₹1,500" or "1,500/-").
- If the bill shows sub-totals for sections, include the individual items, not the sub-totals.

Return your answer strictly in the requested JSON structure.
"""
