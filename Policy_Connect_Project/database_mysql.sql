-- Policy Connect: One Nation, One Policy Platform
-- MySQL Database Schema & Complete Seed Data (All 9 Categories)
-- Department of CSE - Artificial Intelligence & Data Science (SISTec, Bhopal)
-- Minor Project-I (Subject Code: AD-508)

-- --- Section: Database Initialization ---
CREATE DATABASE IF NOT EXISTS policy_connect_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE policy_connect_db;

-- --- Section: Table Definitions (Categories, Schemes, Subscribers) ---
CREATE TABLE IF NOT EXISTS schemes_category (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    slug VARCHAR(150) NOT NULL UNIQUE,
    total_count INT DEFAULT 0,
    icon VARCHAR(50) DEFAULT 'fa-folder'
);

CREATE TABLE IF NOT EXISTS schemes_scheme (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    ministry VARCHAR(255) NOT NULL,
    level VARCHAR(50) DEFAULT 'Central',
    target_group VARCHAR(100) DEFAULT 'All',
    max_income INT DEFAULT 1000000,
    benefits TEXT NOT NULL,
    eligibility TEXT NOT NULL,
    documents TEXT NOT NULL,
    apply_procedure TEXT NOT NULL,
    official_url VARCHAR(255) DEFAULT 'https://www.myscheme.gov.in/',
    is_new_update TINYINT(1) DEFAULT 0,
    update_note VARCHAR(255) DEFAULT '',
    updated_at DATE NOT NULL,
    FOREIGN KEY (category_id) REFERENCES schemes_category(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS schemes_subscriber (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(180) NOT NULL UNIQUE,
    preferred_category VARCHAR(150) DEFAULT 'All',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- --- Section: Seed Data — Categories ---
INSERT INTO schemes_category (id, name, slug, total_count, icon) VALUES
(1, 'Agriculture, Rural & Environment', 'agriculture-rural-environment', 963, 'fa-seedling'),
(2, 'Business & Self-Employed', 'business-self-employed', 960, 'fa-briefcase'),
(3, 'Citizenship, Visa & Passports', 'citizenship-visa-passports', 42, 'fa-passport'),
(4, 'Benefits & Social Development', 'benefits-social-development', 1734, 'fa-hands-holding-circle'),
(5, 'Driving & Transport', 'driving-transport', 150, 'fa-car'),
(6, 'Education & Learning', 'education-learning', 1427, 'fa-graduation-cap'),
(7, 'Defence & Foreign Affairs', 'defence-foreign-affairs', 85, 'fa-shield-halved'),
(8, 'Health & Wellness', 'health-wellness', 335, 'fa-heart-pulse'),
(9, 'Governance & Planning', 'governance-planning', 112, 'fa-landmark');

-- --- Section: Seed Data — Government Schemes ---
INSERT INTO schemes_scheme (category_id, title, ministry, level, target_group, max_income, benefits, eligibility, documents, apply_procedure, official_url, is_new_update, update_note, updated_at) VALUES
(1, 'Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)', 'Ministry of Agriculture & Farmers Welfare', 'Central', 'Farmer', 500000, 'Rs. 6,000 per year in three equal installments of Rs. 2,000 directly into Aadhaar-seeded bank accounts.', 'All landholding farmer families across India with cultivable land records.', 'Aadhaar Card, Landholding Papers (Khasra/Khatauni), Bank Passbook, Mobile Number.', 'Visit pmkisan.gov.in -> Click New Farmer Registration -> Complete Aadhaar e-KYC -> Submit land records.', 'https://pmkisan.gov.in/', 1, 'Latest Update: Aadhaar-based e-KYC & NPCI bank seeding mandatory for upcoming installment.', '2026-11-15'),
(1, 'Pradhan Mantri Fasal Bima Yojana (PMFBY)', 'Ministry of Agriculture & Farmers Welfare', 'Central', 'Farmer', 800000, 'Comprehensive crop insurance against non-preventable natural risks at nominal farmer premium (2% Kharif, 1.5% Rabi).', 'Farmers including sharecroppers and tenant farmers growing notified crops in notified areas.', 'Aadhaar Card, Bank Account Details, Land Possession Certificate (LPC), Sowing Certificate.', 'Apply online via pmfby.gov.in or through nearest CSC / bank branch before seasonal cut-off date.', 'https://pmfby.gov.in/', 0, '', '2026-09-10'),
(2, 'Pradhan Mantri MUDRA Yojana (PMMY)', 'Ministry of Finance', 'Central', 'Entrepreneur', 1500000, 'Collateral-free micro-credit loans up to Rs. 20 Lakh under Shishu, Kishore, Tarun, and Tarun Plus categories.', 'Any Indian citizen with a viable non-farm income-generating business plan in manufacturing, trading, or services.', 'Identity Proof, Address Proof, Business Registration / Udyam Certificate, Quotation of Machinery, 6-month Bank Statement.', 'Register on JanSamarth Portal (jansamarth.in) -> Select Business Activity Loan -> Upload documents -> Choose lender bank.', 'https://www.jansamarth.in/', 1, 'Latest Update: Tarun Plus limit enhanced up to Rs. 20 Lakh for repeat borrowers.', '2026-10-28'),
(2, 'PM SVANidhi (Street Vendors AtmaNirbhar Nidhi)', 'Ministry of Housing & Urban Affairs', 'Central', 'Entrepreneur', 300000, 'Working capital loan starting at Rs. 10,000, scaling to Rs. 20,000 and Rs. 50,000 with 7% interest subsidy and digital cashback.', 'Street vendors vending in urban areas with Certificate of Vending or Letter of Recommendation.', 'Aadhaar Card, Voter ID, Vending Certificate / LOR from ULB, Bank Account linked with Mobile.', 'Apply via pmsvanidhi.mohua.gov.in or visit nearest Common Service Centre (CSC).', 'https://pmsvanidhi.mohua.gov.in/', 0, '', '2026-08-19'),
(3, 'Passport Seva & mPassport Police App Fast-Track Service', 'Ministry of External Affairs (MEA)', 'Central', 'All', 2000000, 'Digital passport issuance, renewal, and Tatkaal processing with paperless DigiLocker document verification and 5-day police verification.', 'All Indian citizens applying for fresh Ordinary Passport, re-issue, or Police Clearance Certificate (PCC).', 'Aadhaar Card / DigiLocker e-Aadhaar, PAN Card, Birth Certificate / 10th Marksheet, Address Proof.', 'Register on passportindia.gov.in -> Fill online application -> Pay fee & book PSK/POPSK appointment -> Complete biometric verification.', 'https://www.passportindia.gov.in/', 1, 'Latest Update: DigiLocker paperless verification & mPassport Police App active across all Passport Seva Kendras.', '2026-11-12'),
(3, 'Overseas Citizen of India (OCI) Card & e-Visa Facilitation', 'Ministry of Home Affairs (MHA)', 'Central', 'All', 2000000, 'Multiple-entry, multi-purpose lifelong visa for visiting India and parity with NRIs in economic, financial, and educational fields.', 'Foreign nationals of Indian origin who were eligible to become citizens of India on 26.01.1950 or belonged to a territory that became part of India.', 'Current Foreign Passport, Proof of Indian Origin, Address Proof, Recent Photograph.', 'Apply online at ociservices.gov.in -> Upload documents & photo -> Submit application at nearest Indian Mission / FRRO.', 'https://ociservices.gov.in/', 0, '', '2026-10-05'),
(4, 'Mukhyamantri Ladli Behna Yojana (Madhya Pradesh)', 'Women & Child Development Dept, Govt. of MP', 'State (MP)', 'Woman', 250000, 'Monthly financial assistance of Rs. 1,250 transferred directly via DBT to eligible women.', 'Married/widowed/divorced women aged 21-60 years who are permanent residents of Madhya Pradesh with family income below Rs. 2.5 Lakh.', 'Samagra ID, Aadhaar Card, DBT-enabled Bank Account, Registered Mobile Number.', 'Visit Gram Panchayat / Ward Office with Samagra & Aadhaar -> Complete live photo & e-KYC -> Receive acknowledgement slip.', 'https://cmladlibahna.mp.gov.in/', 1, 'Latest Update: Next monthly DBT installment disbursement window active; verify Samagra e-KYC.', '2026-11-18'),
(4, 'Pradhan Mantri Awas Yojana - Urban (PMAY-U 2.0)', 'Ministry of Housing & Urban Affairs', 'Central', 'All', 900000, 'Financial assistance and interest subsidy for constructing or purchasing an all-weather pucca house.', 'EWS, LIG, and MIG urban families not owning a pucca house anywhere in India.', 'Aadhaar Details of all family members, Income Certificate, Bank Passbook, Land/Property Documents.', 'Apply online at pmaymis.gov.in under Citizen Assessment -> Fill family & income details -> Submit.', 'https://pmaymis.gov.in/', 1, 'Latest Update: PMAY-U 2.0 beneficiary registration open for EWS/LIG/MIG households.', '2026-11-05'),
(5, 'PM E-DRIVE Electric Vehicle Subsidy Scheme', 'Ministry of Heavy Industries', 'Central', 'All', 1500000, 'Upfront purchase incentive on electric two-wheelers, three-wheelers, e-ambulances, and e-trucks via e-Voucher.', 'Indian citizens and fleet operators purchasing registered EVs with advanced battery technology.', 'Aadhaar Card, Driving Licence, Vehicle Registration (Vahan), Dealer Invoice.', 'Purchase eligible EV at authorized dealer -> Generate Aadhaar-authenticated e-Voucher on pmedrive.heavyindustries.gov.in.', 'https://pmedrive.heavyindustries.gov.in/', 1, 'Latest Update: Aadhaar-authenticated e-Voucher generation mandatory at dealership.', '2026-10-12'),
(5, 'Sarathi Parivahan Contactless Driving Licence & RC Services', 'Ministry of Road Transport & Highways (MoRTH)', 'Central', 'All', 2000000, 'Faceless online Learner Licence test, DL renewal, address change, and digital RC/DL storage via DigiLocker & mParivahan.', 'Indian citizens aged 18+ (16+ for gearless vehicles up to 50cc) with valid Aadhaar authentication.', 'Aadhaar Card, Age Proof, Address Proof, Medical Certificate (Form 1A where applicable).', 'Visit parivahan.gov.in -> Select State -> Choose Aadhaar e-KYC contactless service -> Complete online test / upload documents.', 'https://parivahan.gov.in/', 0, '', '2026-09-14'),
(6, 'National Scholarship Portal (NSP) Post-Matric Scholarship', 'Ministry of Electronics & IT / Social Justice', 'Central', 'Student', 250000, 'Full tuition fee reimbursement and monthly maintenance allowance for higher education students.', 'Students belonging to SC/ST/OBC/Minority categories studying in Class 11 to PhD with family income up to Rs. 2.5 Lakh.', 'NSP OTR ID, Aadhaar Card, Previous Year Marksheet, Caste & Income Certificate, Bonafide Student Certificate.', 'Complete One-Time Registration (OTR) on scholarships.gov.in -> Fill application form -> Institute biometric verification.', 'https://scholarships.gov.in/', 1, 'Latest Update: NSP OTR & biometric authentication window open for Academic Session 2026-27.', '2026-11-17'),
(6, 'Mukhyamantri Medhavi Vidyarthi Yojana (MMVY - MP)', 'Dept. of Technical Education, Govt. of MP', 'State (MP)', 'Student', 600000, '100% tuition fee waiver for meritorious students admitted to engineering, medical, law, and undergraduate colleges.', 'MP domicile students scoring 70%+ in MP Board (or 85%+ in CBSE/ICSE) Class 12 with annual family income below Rs. 6 Lakh.', 'Samagra ID, Class 10 & 12 Marksheets, JEE/NEET Scorecard, College Admission Slip, Income Certificate.', 'Register on MP State Scholarship Portal 2.0 (scholarshipportal.mp.nic.in) -> Upload admission & fee receipt -> Institute verification.', 'https://scholarshipportal.mp.nic.in/', 0, '', '2026-09-22'),
(7, 'Agnipath Scheme & Agniveer Recruitment Portal', 'Ministry of Defence', 'Central', 'Student', 1500000, '4-year service opportunity in Indian Army, Navy, and Air Force with monthly package up to Rs. 40,000, Rs. 48 Lakh insurance cover, and Rs. 11.71 Lakh tax-free Seva Nidhi exit package.', 'Unmarried Indian youth aged 17.5 to 21 years meeting Class 10/12 educational and physical standards.', 'Aadhaar Card, Class 10/12 Marksheets, Domicile Certificate, Caste/NCC Certificates, Character Certificate.', 'Register on joinindianarmy.nic.in / agnipathvayu.cdac.in -> Appear for Online CEE -> Physical Fitness & Medical Test.', 'https://joinindianarmy.nic.in/', 1, 'Latest Update: Online Common Entrance Exam (CEE) registration window open for Agniveer intake.', '2026-11-14'),
(7, 'Prime Minister Scholarship Scheme (PMSS) for Wards of Armed Forces', 'Kendriya Sainik Board, Ministry of Defence', 'Central', 'Student', 1500000, 'Monthly scholarship of Rs. 3,000 for girls and Rs. 2,500 for boys pursuing professional degree courses (B.Tech, MBBS, BBA, BCA, MBA).', 'Dependent wards and widows of Ex-Servicemen and Ex-Coast Guard personnel enrolled in first-year professional courses.', 'Ex-Servicemen Identity Card, PPO Copy, Class 12 Marksheet, Bonafide College Certificate, Aadhaar-seeded Bank Passbook.', 'Apply online at ksb.gov.in -> Upload Zila Sainik Board verified documents -> Submit for KSB approval.', 'https://ksb.gov.in/', 0, '', '2026-10-08'),
(8, 'Ayushman Bharat Pradhan Mantri Jan Arogya Yojana (AB-PMJAY)', 'National Health Authority (NHA)', 'Central', 'Senior Citizen', 1000000, 'Cashless secondary and tertiary hospitalisation cover of Rs. 5 Lakh per family per year across empanelled hospitals.', 'Bottom 40% economically vulnerable families and all senior citizens aged 70 years and above (irrespective of income).', 'Aadhaar Card, Ration Card / Samagra ID, Mobile Number for OTP.', 'Visit beneficiary.nha.gov.in -> Login with Mobile OTP -> Verify e-KYC -> Download Ayushman Card.', 'https://beneficiary.nha.gov.in/', 1, 'Latest Update: Ayushman Vay Vandana Card active for all senior citizens aged 70+.', '2026-11-10'),
(8, 'Pradhan Mantri Bhartiya Janaushadhi Pariyojana (PMBJP)', 'Ministry of Chemicals & Fertilizers', 'Central', 'All', 2000000, 'Quality generic medicines and surgical items at 50% to 80% lower prices than branded equivalents across 14,000+ Janaushadhi Kendras.', 'All citizens across India can purchase generic medicines with a valid doctor prescription.', 'Doctor Prescription, Aadhaar Card (for Kendra entrepreneurship application).', 'Locate nearest Kendra on janaushadhi.gov.in or Sugam App -> Present prescription -> Purchase affordable generic medicines.', 'https://janaushadhi.gov.in/', 0, '', '2026-09-18'),
(9, 'Digital India UMANG & DigiLocker Unified Governance Portal', 'Ministry of Electronics & Information Technology (MeitY)', 'Central', 'All', 2000000, 'Single mobile & web platform integrating 2,000+ Central/State e-Governance services (EPFO, PAN, Ration Card, Caste/Income Certificates) with legally valid digital documents.', 'Every Indian resident with an Aadhaar-linked mobile number.', 'Aadhaar Card, Registered Mobile Number.', 'Visit web.umang.gov.in or digilocker.gov.in -> Sign up with Mobile/Aadhaar OTP -> Access certificates & citizen services.', 'https://web.umang.gov.in/', 1, 'Latest Update: One Nation One Subscription & Digital Birth/Income Certificate integration live on UMANG.', '2026-11-16'),
(9, 'MP e-District Lok Seva Guarantee Portal', 'Dept. of Public Service Management, Govt. of MP', 'State (MP)', 'All', 2000000, 'Time-bound online issuance of Domicile (Mool Niwasi), Income, Caste, and Birth/Death certificates within guaranteed SLA days.', 'Permanent residents of Madhya Pradesh requiring statutory citizen certificates.', 'Samagra ID, Aadhaar Card, Self-Declaration Affidavit, Passport Photo.', 'Apply online at mpedistrict.gov.in or visit nearest Lok Seva Kendra -> Submit application & track status via SMS.', 'https://mpedistrict.gov.in/', 0, '', '2026-10-20');
