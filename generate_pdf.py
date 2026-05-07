from fpdf import FPDF

class PDF(FPDF):
    def header(self):
        self.set_font("Arial", "B", 15)
        self.cell(0, 10, "Acme Corp Customer Support Policy", 0, 1, "C")
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font("Arial", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}", 0, 0, "C")

def create_sample_pdf():
    pdf = PDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    
    content = """
1. Return Policy
Customers can return any physical product within 30 days of receipt. The product must be in its original packaging and undamaged. Digital products are non-refundable once downloaded or accessed. For returns, customers must initiate a request via the Returns Portal. A return shipping fee of $5.99 will be deducted from the refund unless the item was defective upon arrival.

2. Refund Processing Time
Once a returned item is received at our warehouse, it takes 3-5 business days to inspect and process the return. Refunds will be issued to the original payment method. Depending on the customer's bank, it may take an additional 5-7 business days for the funds to appear in their account.

3. Warranty Claims
All electronics come with a 1-year limited warranty covering manufacturing defects. It does not cover accidental damage, water damage, or normal wear and tear. To file a warranty claim, customers need to provide the order number, a description of the issue, and photographic evidence. Claims are processed within 48 hours.

4. Account Security & Password Reset
If a customer forgets their password, they can use the 'Forgot Password' link on the login page. An email with a reset link will be sent. For security reasons, the link expires in 15 minutes. Support agents are not authorized to manually reset passwords. If a customer suspects unauthorized access, they should contact the Fraud Department immediately at fraud@acmecorp.com.

5. Subscription Cancellation
Subscriptions can be canceled at any time through the Account Settings page under 'Billing'. Cancellations must be made at least 24 hours before the next billing cycle to avoid being charged for the following month. We do not offer prorated refunds for mid-cycle cancellations.

6. Escalation Procedures
If an issue cannot be resolved by standard policies or requires exceptions, the support agent should escalate the ticket to a Tier 2 Specialist. Escalations include: repeated complaints, refund requests beyond the 30-day window, legal threats, or suspected fraud.
    """
    
    for line in content.split("\n"):
        pdf.multi_cell(0, 10, line)
        
    pdf.output("customer_support_knowledge_base.pdf")
    print("PDF created successfully!")

if __name__ == "__main__":
    create_sample_pdf()
