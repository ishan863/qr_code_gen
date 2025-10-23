import pandas as pd
from pathlib import Path

# Sample data for 20 employees with new column structure: Company, Name, Designation, Phone, BloodGroup, Address
sample = [
    {"Company": "Sandha Global IT", "Name": "Ramesh Kumar", "Designation": "Software Engineer", "Phone": "+919876543210", "BloodGroup": "B+", "Address": "Sundargarh, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Suresh Das", "Designation": "Project Manager", "Phone": "+918765432109", "BloodGroup": "O+", "Address": "Jharsuguda, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Binod Pradhan", "Designation": "Team Lead", "Phone": "+919112233445", "BloodGroup": "AB+", "Address": "Rourkela, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Chandan Nayak", "Designation": "UI/UX Designer", "Phone": "+918754213698", "BloodGroup": "A+", "Address": "Sambalpur, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Priya Sharma", "Designation": "Business Analyst", "Phone": "+919998887776", "BloodGroup": "O-", "Address": "Bhubaneswar, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Rahul Singh", "Designation": "DevOps Engineer", "Phone": "+918887776665", "BloodGroup": "A-", "Address": "Cuttack, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Anjali Mishra", "Designation": "QA Engineer", "Phone": "+917776665554", "BloodGroup": "B-", "Address": "Berhampur, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Vikash Patel", "Designation": "Data Scientist", "Phone": "+916665554443", "BloodGroup": "AB-", "Address": "Balasore, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Neha Gupta", "Designation": "Frontend Developer", "Phone": "+915554443332", "BloodGroup": "O+", "Address": "Puri, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Amit Jena", "Designation": "Backend Developer", "Phone": "+914443332221", "BloodGroup": "A+", "Address": "Angul, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Sita Devi", "Designation": "HR Manager", "Phone": "+913332221110", "BloodGroup": "B+", "Address": "Dhenkanal, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Manoj Sahu", "Designation": "System Admin", "Phone": "+912221110009", "BloodGroup": "AB+", "Address": "Koraput, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Kavita Roy", "Designation": "Technical Writer", "Phone": "+911110009998", "BloodGroup": "O-", "Address": "Mayurbhanj, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Deepak Mohan", "Designation": "Database Admin", "Phone": "+910009998887", "BloodGroup": "A-", "Address": "Kalahandi, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Ritu Agarwal", "Designation": "Product Manager", "Phone": "+919998887770", "BloodGroup": "B-", "Address": "Nabarangpur, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Santosh Kumar", "Designation": "Security Analyst", "Phone": "+918887776660", "BloodGroup": "AB-", "Address": "Rayagada, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Pooja Tripathi", "Designation": "Marketing Executive", "Phone": "+917776665550", "BloodGroup": "O+", "Address": "Ganjam, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Rajesh Pandey", "Designation": "Sales Manager", "Phone": "+916665554440", "BloodGroup": "A+", "Address": "Kendrapara, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Sunita Behera", "Designation": "Finance Manager", "Phone": "+915554443330", "BloodGroup": "B+", "Address": "Jajpur, Odisha"},
    {"Company": "Sandha Global IT", "Name": "Gopal Nanda", "Designation": "Operations Head", "Phone": "+914443332220", "BloodGroup": "AB+", "Address": "Keonjhar, Odisha"},
]

df = pd.DataFrame(sample)
df.to_excel(Path(__file__).parent / "employees.xlsx", index=False)
print("Sample employees.xlsx created in project root.")
