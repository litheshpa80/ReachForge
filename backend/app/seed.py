from sqlalchemy.orm import Session
from .models import Startup, Founder

# Small, source-attributed research sample. These sources support the founder/company association.
# No personal founder email addresses are guessed or inserted.
SAMPLE = [
    ("Razorpay", "Fintech", "Bengaluru", 2014, "Payments and financial infrastructure for businesses.", "https://razorpay.com", "https://razorpay.com/newsroom/leadership-team/", [
        ("Harshil Mathur", "Co-founder & CEO"), ("Shashank Kumar", "Co-founder")
    ]),
    ("Zerodha", "Fintech", "Bengaluru", 2010, "Discount brokerage and investing platform.", "https://zerodha.com", "https://zerodha.com/about/", [
        ("Nithin Kamath", "Founder & CEO"), ("Nikhil Kamath", "Co-founder")
    ]),
    ("Meesho", "E-commerce", "Bengaluru", 2015, "E-commerce marketplace focused on making online commerce accessible.", "https://meesho.com", "https://www.meesho.io/life", [
        ("Vidit Aatrey", "Co-founder & CEO"), ("Sanjeev Barnwal", "Co-founder & CTO")
    ]),
    ("Postman", "Developer Tools", "Bengaluru", 2014, "API platform for building and using APIs.", "https://www.postman.com", "https://www.postman.com/company/about-postman/", [
        ("Abhinav Asthana", "Co-founder"), ("Ankit Sobti", "Co-founder"), ("Abhijit Kane", "Co-founder")
    ]),
    ("PhonePe", "Fintech", "Bengaluru", 2015, "Digital payments and financial services platform.", "https://www.phonepe.com", "https://www.phonepe.com/about-us/", [
        ("Sameer Nigam", "Founder & CEO"), ("Rahul Chari", "Founder & CTO"), ("Burzin Engineer", "Founder")
    ]),
    ("Groww", "Fintech", "Bengaluru", 2016, "Digital investment platform for retail investors.", "https://groww.in", "https://groww.in/investor-relations/our-story", [
        ("Lalit Keshre", "Co-founder & CEO"), ("Harsh Jain", "Co-founder"), ("Ishan Bansal", "Co-founder"), ("Neeraj Singh", "Co-founder")
    ]),
    ("Freshworks", "SaaS", "Chennai / San Mateo", 2010, "Customer and employee experience software.", "https://www.freshworks.com", "https://www.freshworks.com/theworks/company-news/freshworks-golden-birthday-13/", [
        ("Girish Mathrubootham", "Co-founder"), ("Shan Krishnasamy", "Co-founder")
    ]),
    ("Ather Energy", "Mobility", "Bengaluru", 2013, "Electric two-wheelers and charging infrastructure.", "https://www.atherenergy.com", "https://respark.iitm.ac.in/Ather-Energy", [
        ("Tarun Mehta", "Co-founder & CEO"), ("Swapnil Jain", "Co-founder & CTO")
    ]),
    ("Sarvam AI", "AI", "Bengaluru", 2023, "Building generative AI models and applications for India.", "https://www.sarvam.ai", "https://www.sarvam.ai/about-us", [
        ("Vivek Raghavan", "Co-founder"), ("Pratyush Kumar", "Co-founder")
    ]),
    ("Rapido", "Mobility", "Bengaluru", 2015, "Bike taxi and mobility platform.", "https://www.rapido.bike", "https://rapido.bike/About", [
        ("Aravind Sanka", "Founder"), ("Pavan Guntupalli", "Founder"), ("Rishikesh SR", "Founder")
    ]),
    ("Practo", "Healthtech", "Bengaluru", 2008, "Healthcare discovery and practice management platform.", "https://www.practo.com", "https://www.practo.com/company/leadership?override=true", [
        ("Shashank ND", "Founder & CEO"), ("Abhinav Lal", "Co-founder"), ("Siddhartha Nihalani", "Co-founder")
    ]),
    ("CRED", "Fintech", "Bengaluru", 2018, "Members-focused fintech and credit card payments platform.", "https://cred.club", "https://newsroom.cred.club/cred-to-raise-8-550-crore-us-900m-from-meta/", [
        ("Kunal Shah", "Founder (former CEO)")
    ]),
]

def seed_if_empty(db: Session):
    if db.query(Startup).first():
        return

    for name, sector, city, year, desc, website, source, founders in SAMPLE:
        startup = Startup(
            name=name,
            sector=sector,
            city=city,
            founded_year=year,
            description=desc,
            website=website,
            source_url=source,
            stage="Research sample",
        )
        for founder_name, role in founders:
            startup.founders.append(
                Founder(
                    name=founder_name,
                    role=role,
                    email=None,
                    email_status="Not sourced",
                    evidence_url=source,
                )
            )
        db.add(startup)

    db.commit()
