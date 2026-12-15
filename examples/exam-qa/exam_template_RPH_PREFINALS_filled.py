import sys
import re
from reportlab.lib.pagesizes import letter
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib import colors

# =====================================================================
# REQUIRED INFORMATION: Filled out for RPH 2nd Year, 1st Term Pre-Finals
# =====================================================================
EXAM_YEAR_LEVEL = "2nd Year"
EXAM_TERM = "1st Term"
EXAM_TYPE = "PRE-FINALS"
EXAM_SUBJECT = "RPH"
HANDOUTS = "05 Handout 1A (Democracy and Contemporary Challenges), 06 Handout 1A (The Bangsamoro Struggle and Peace Process)"

# Validation Check
if not EXAM_YEAR_LEVEL or not EXAM_TERM or not EXAM_TYPE or not EXAM_SUBJECT or not HANDOUTS:
    raise ValueError(
        "\n[ERROR] Missing required details!\n"
        "You MUST provide the EXAM_YEAR_LEVEL, EXAM_TERM, EXAM_TYPE, EXAM_SUBJECT, and HANDOUTS.\n"
        "The PDF will not be generated without these.\n"
        "If you are an AI, you MUST prompt the user for the Handouts before proceeding."
    )

# =====================================================================
# DATA STRUCTURE
# Complete 35-item Pre-Finals questions and verified answers
# =====================================================================
questions_data = [
    {
        "number": 1,
        "question": "It refers to the peaceful uprising from February 22 to 25, 1986, along Epifanio de los Santos Avenue that led to the removal of Ferdinand Marcos Sr. and the restoration of democracy in the Philippines.",
        "options": [
            "A. EDSA II",
            "B. People Power Revolution",
            "C. Mendiola March",
            "D. First Quarter Storm"
        ],
        "answer": "B. People Power Revolution"
    },
    {
        "number": 2,
        "question": "Who was the Archbishop of Manila who used Radio Veritas to call on Filipinos to protect rebel soldiers and participate in the 1986 peaceful revolution?",
        "options": [
            "A. Jaime Cardinal Sin",
            "B. Juan Ponce Enrile",
            "C. Fidel V. Ramos",
            "D. Benigno Aquino Jr."
        ],
        "answer": "A. Jaime Cardinal Sin"
    },
    {
        "number": 3,
        "question": "Which high-ranking military official defected from Ferdinand Marcos Sr. alongside Juan Ponce Enrile, took refuge in Camp Crame, and later served as the 12th President of the Philippines?",
        "options": [
            "A. Joseph Estrada",
            "B. Gregorio Honasan",
            "C. Fidel V. Ramos",
            "D. Fabian Ver"
        ],
        "answer": "C. Fidel V. Ramos"
    },
    {
        "number": 4,
        "question": "Which independent election watchdog's count showed Corazon Aquino leading in the February 7, 1986 Snap Elections, fueling allegations of electoral fraud?",
        "options": [
            "A. COMELEC",
            "B. NAMFREL",
            "C. PPCRV",
            "D. Sandiganbayan"
        ],
        "answer": "B. NAMFREL"
    },
    {
        "number": 5,
        "question": "This landmark charter ratified on February 2, 1987, restored democracy, re-established checks and balances, introduced a Bill of Rights, and limited executive power.",
        "options": [
            "A. 1935 Constitution",
            "B. 1973 Constitution",
            "C. Freedom Constitution",
            "D. 1987 Constitution"
        ],
        "answer": "D. 1987 Constitution"
    },
    {
        "number": 6,
        "question": "What 1988 agrarian policy under the Corazon Aquino administration aimed to redistribute land to farmers but faced landowner resistance and legal loopholes?",
        "options": [
            "A. Comprehensive Agrarian Reform Program (CARP)",
            "B. Electric Power Crisis Act",
            "C. Philippine Economic Stimulus Package",
            "D. Sin Tax Reform Law"
        ],
        "answer": "A. Comprehensive Agrarian Reform Program (CARP)"
    },
    {
        "number": 7,
        "question": "What tragic event occurred on January 22, 1987, involving the violent dispersal of land reform protesters that resulted in deaths and injuries?",
        "options": [
            "A. Jabidah Massacre",
            "B. Mendiola Massacre",
            "C. Plaza Miranda Bombing",
            "D. EDSA II Uprising"
        ],
        "answer": "B. Mendiola Massacre"
    },
    {
        "number": 8,
        "question": "Under whose presidency did the Philippines become known as a 'Tiger Cub Economy' following energy reforms and the 1996 peace deal with the MNLF?",
        "options": [
            "A. Corazon Aquino",
            "B. Fidel V. Ramos",
            "C. Joseph Estrada",
            "D. Gloria Macapagal-Arroyo"
        ],
        "answer": "B. Fidel V. Ramos"
    },
    {
        "number": 9,
        "question": "Which Philippine president promoted the governance program 'Daang Matuwid' with the slogan 'Kung walang korap, walang mahirap'?",
        "options": [
            "A. Benigno 'Noynoy' Aquino III",
            "B. Rodrigo Duterte",
            "C. Ferdinand 'Bongbong' Marcos Jr.",
            "D. Joseph Estrada"
        ],
        "answer": "A. Benigno 'Noynoy' Aquino III"
    },
    {
        "number": 10,
        "question": "What was the flagship infrastructure development program launched by President Ferdinand 'Bongbong' Marcos Jr.?",
        "options": [
            "A. Build, Build, Build",
            "B. Philippine Economic Stimulus Package",
            "C. Build Better More (BBM)",
            "D. Erap para sa Mahirap"
        ],
        "answer": "C. Build Better More (BBM)"
    },
    {
        "number": 11,
        "question": "Who founded the Moro National Liberation Front (MNLF) in the late 1960s and played a key role in the 1976 Tripoli Agreement and the 1996 Final Peace Agreement?",
        "options": [
            "A. Salamat Hashim",
            "B. Nur Misuari",
            "C. Murad Ebrahim",
            "D. Sultan Kudarat"
        ],
        "answer": "B. Nur Misuari"
    },
    {
        "number": 12,
        "question": "Who founded the Moro Islamic Liberation Front (MILF) after splitting from the MNLF in the late 1970s and led negotiations toward the Comprehensive Agreement on the Bangsamoro?",
        "options": [
            "A. Nur Misuari",
            "B. Benigno Aquino III",
            "C. Salamat Hashim",
            "D. Fidel V. Ramos"
        ],
        "answer": "C. Salamat Hashim"
    },
    {
        "number": 13,
        "question": "Which 1976 agreement between the Philippine government and the MNLF granted limited autonomy in Mindanao but was not fully implemented?",
        "options": [
            "A. Tripoli Agreement",
            "B. Comprehensive Agreement on the Bangsamoro",
            "C. Bangsamoro Organic Law",
            "D. Final Peace Agreement"
        ],
        "answer": "A. Tripoli Agreement"
    },
    {
        "number": 14,
        "question": "Which landmark 2014 peace deal signed under President Benigno Aquino III paved the way for the Bangsamoro Organic Law (BOL)?",
        "options": [
            "A. 1976 Tripoli Agreement",
            "B. 1996 Final Peace Agreement",
            "C. Comprehensive Agreement on the Bangsamoro (CAB)",
            "D. Electric Power Crisis Act"
        ],
        "answer": "C. Comprehensive Agreement on the Bangsamoro (CAB)"
    },
    {
        "number": 15,
        "question": "Which Philippine president signed the Bangsamoro Organic Law (BOL), leading to the transition from ARMM to BARMM in 2019?",
        "options": [
            "A. Fidel V. Ramos",
            "B. Gloria Macapagal-Arroyo",
            "C. Benigno Aquino III",
            "D. Rodrigo Duterte"
        ],
        "answer": "D. Rodrigo Duterte"
    },
    {
        "number": 16,
        "question": "How did the assassination of Benigno 'Ninoy' Aquino Jr. on August 21, 1983, contribute to the 1986 People Power Revolution?",
        "options": [
            "A. It led directly to the signing of the 1987 Constitution.",
            "B. It fueled widespread public outrage and united the political opposition against the Marcos regime.",
            "C. It prompted the immediate withdrawal of U.S. military bases from the Philippines.",
            "D. It resulted in the creation of the Autonomous Region in Muslim Mindanao."
        ],
        "answer": "B. It fueled widespread public outrage and united the political opposition against the Marcos regime."
    },
    {
        "number": 17,
        "question": "Which of the following best describes the significance of the 1986 EDSA People Power Revolution in Philippine history?",
        "options": [
            "A. It demonstrated that violent armed struggle is the sole path to political reform.",
            "B. It marked a peaceful transition that restored democratic governance and civil liberties through collective action.",
            "C. It permanently eliminated poverty, corruption, and elite political influence in the country.",
            "D. It established an authoritarian system to stabilize the national economy."
        ],
        "answer": "B. It marked a peaceful transition that restored democratic governance and civil liberties through collective action."
    },
    {
        "number": 18,
        "question": "Which of the following was NOT a major challenge faced by the administration of President Corazon Aquino from 1986 to 1992?",
        "options": [
            "A. Repeated military coup attempts in 1987 and 1989",
            "B. Landowner resistance and legal loopholes against CARP",
            "C. Economic difficulties and entrenched elite interests",
            "D. An impeachment trial over the 'Hello, Garci' wiretapping scandal"
        ],
        "answer": "D. An impeachment trial over the 'Hello, Garci' wiretapping scandal"
    },
    {
        "number": 19,
        "question": "What did the Philippine Senate's rejection of the extension of U.S. military bases in 1991 signify?",
        "options": [
            "A. A return to authoritarian rule under military supervision",
            "B. Growing nationalist sentiment and an assertion of Philippine sovereignty",
            "C. The abandonment of all diplomatic relations with Western countries",
            "D. The immediate resolution of the Mindanao armed conflict"
        ],
        "answer": "B. Growing nationalist sentiment and an assertion of Philippine sovereignty"
    },
    {
        "number": 20,
        "question": "How did President Fidel V. Ramos address the severe power crisis inherited from the previous administration?",
        "options": [
            "A. By nationalizing all private utility companies without compensation",
            "B. By introducing energy reforms, encouraging private power producers, and passing the Electric Power Crisis Act",
            "C. By suspending industrial operations across Metro Manila",
            "D. By launching the 'Build, Build, Build' infrastructure program"
        ],
        "answer": "B. By introducing energy reforms, encouraging private power producers, and passing the Electric Power Crisis Act"
    },
    {
        "number": 21,
        "question": "What political event led to the removal of President Joseph Estrada from office in January 2001?",
        "options": [
            "A. The 1986 EDSA People Power Revolution",
            "B. A formal conviction by the International Criminal Court",
            "C. Corruption scandals that triggered mass mobilization in EDSA II",
            "D. The dismissal of an impeachment complaint in the House of Representatives"
        ],
        "answer": "C. Corruption scandals that triggered mass mobilization in EDSA II"
    },
    {
        "number": 22,
        "question": "Which statement is TRUE regarding the presidency and post-presidency of Gloria Macapagal-Arroyo?",
        "options": [
            "A. She was removed from office through a successful Senate impeachment conviction in 2005.",
            "B. She oversaw infrastructure projects and the Philippine Economic Stimulus Package, though her term faced governance controversies like the 'Hello, Garci' scandal.",
            "C. She authored the Sin Tax Reform Law and launched the 'Daang Matuwid' campaign.",
            "D. She was the first female president of the Philippines and Asia."
        ],
        "answer": "B. She oversaw infrastructure projects and the Philippine Economic Stimulus Package, though her term faced governance controversies like the 'Hello, Garci' scandal."
    },
    {
        "number": 23,
        "question": "Which of the following is NOT listed as an achievement or initiative of President Benigno 'Noynoy' Aquino III?",
        "options": [
            "A. Securing a favorable South China Sea arbitration ruling",
            "B. Passing the Sin Tax Reform Law and improving healthcare",
            "C. Promoting transparency through the 'Daang Matuwid' program",
            "D. Signing the Electric Power Crisis Act to resolve rolling blackouts"
        ],
        "answer": "D. Signing the Electric Power Crisis Act to resolve rolling blackouts"
    },
    {
        "number": 24,
        "question": "How did President Rodrigo Duterte's administration reshape political discourse in the contemporary Philippines?",
        "options": [
            "A. It shifted toward strong executive action and populist rhetoric, sparking intense debates over human rights and the rule of law during the 'War on Drugs.'",
            "B. It abolished all national infrastructure programs in favor of agrarian redistribution.",
            "C. It relied primarily on international arbitration rather than domestic security campaigns.",
            "D. It restored the 1973 Constitution and dissolved Congress."
        ],
        "answer": "A. It shifted toward strong executive action and populist rhetoric, sparking intense debates over human rights and the rule of law during the 'War on Drugs.'"
    },
    {
        "number": 25,
        "question": "A factory worker holds a college degree in engineering but works part-time as a delivery rider because of a lack of matching job opportunities and low wages. Which contemporary challenge in the Philippines does this best illustrate?",
        "options": [
            "A. Digital divide and misinformation",
            "B. Unemployment and underemployment",
            "C. Environmental degradation and climate change",
            "D. Overpopulation and urbanization"
        ],
        "answer": "B. Unemployment and underemployment"
    },
    {
        "number": 26,
        "question": "Which of the following best explains how the 'Digital Divide and Misinformation' affects contemporary Philippine democracy?",
        "options": [
            "A. Equal internet access across all rural areas has eliminated political polarization.",
            "B. Unequal internet access between urban and rural areas, alongside fake news on social media, distorts public perception and decision-making.",
            "C. Digitalization has completely replaced traditional education and healthcare systems.",
            "D. Social media regulations have prevented any spread of false information during elections."
        ],
        "answer": "B. Unequal internet access between urban and rural areas, alongside fake news on social media, distorts public perception and decision-making."
    },
    {
        "number": 27,
        "question": "What were the primary historical roots of the Bangsamoro conflict in Mindanao?",
        "options": [
            "A. Refusal of Mindanao sultanates to engage in trade with neighboring Asian kingdoms",
            "B. Disruption of pre-colonial self-governing sultanates by colonization and subsequent policies on land ownership, migration, and resource control that marginalized Muslims",
            "C. The immediate abolition of the Bangsamoro Autonomous Region in Muslim Mindanao in 1976",
            "D. Religious conflicts between the MNLF and United Nations peacekeeping forces"
        ],
        "answer": "B. Disruption of pre-colonial self-governing sultanates by colonization and subsequent policies on land ownership, migration, and resource control that marginalized Muslims"
    },
    {
        "number": 28,
        "question": "How did the Moro Islamic Liberation Front (MILF) emerge in the late 1970s?",
        "options": [
            "A. It was established by the Philippine government to replace the Autonomous Region in Muslim Mindanao.",
            "B. It split from the Moro National Liberation Front (MNLF) due to disagreements over peace talks and continued armed resistance before later negotiating the CAB.",
            "C. It was formed by Spanish colonial authorities to administer Mindanao sultanates.",
            "D. It emerged after the ratification of the Bangsamoro Organic Law in 2019."
        ],
        "answer": "B. It split from the Moro National Liberation Front (MNLF) due to disagreements over peace talks and continued armed resistance before later negotiating the CAB."
    },
    {
        "number": 29,
        "question": "How does the Bangsamoro Autonomous Region in Muslim Mindanao (BARMM) differ structurally from the former ARMM?",
        "options": [
            "A. BARMM operates under a parliamentary system that grants greater regional autonomy and self-governance.",
            "B. BARMM eliminated all local elections and placed Mindanao under direct military rule.",
            "C. BARMM was created by the 1976 Tripoli Agreement rather than the Bangsamoro Organic Law.",
            "D. BARMM restricts governance exclusively to non-Muslim settlers in Mindanao."
        ],
        "answer": "A. BARMM operates under a parliamentary system that grants greater regional autonomy and self-governance."
    },
    {
        "number": 30,
        "question": "Which pairing of historical figures and their contributions to the Bangsamoro peace process is INCORRECT?",
        "options": [
            "A. Fidel V. Ramos - Facilitated the 1996 Final Peace Agreement with the MNLF",
            "B. Benigno Aquino III - Finalized the 2014 Comprehensive Agreement on the Bangsamoro (CAB)",
            "C. Rodrigo Duterte - Signed the Bangsamoro Organic Law (BOL) creating BARMM",
            "D. Corazon Aquino - Founded the Moro Islamic Liberation Front (MILF) in the late 1970s"
        ],
        "answer": "D. Corazon Aquino - Founded the Moro Islamic Liberation Front (MILF) in the late 1970s"
    },
    {
        "number": 31,
        "question": "Why is comprehensive support beyond weapons collection necessary for the disarmament and reintegration of former MILF combatants?",
        "options": [
            "A. Without livelihood programs, education, psychosocial services, and community acceptance, former combatants risk renewed instability and marginalization.",
            "B. International treaties prohibit former combatants from participating in civilian agriculture or trade.",
            "C. Disarmament automatically resolves all clan feuds (rido) and infrastructure gaps in rural areas.",
            "D. Reintegration applies only to national military officials rather than local Bangsamoro communities."
        ],
        "answer": "A. Without livelihood programs, education, psychosocial services, and community acceptance, former combatants risk renewed instability and marginalization."
    },
    {
        "number": 32,
        "question": "Which of the following is NOT identified in the handout as an ongoing challenge in the Bangsamoro region?",
        "options": [
            "A. Poverty and infrastructure gaps in roads, schools, healthcare, and electricity",
            "B. Security threats from violent extremists, private militias, and clan feuds (rido)",
            "C. Disarmament and socio-economic reintegration of MILF combatants",
            "D. Over-industrialization and excessive foreign direct investment in rural communities"
        ],
        "answer": "D. Over-industrialization and excessive foreign direct investment in rural communities"
    },
    {
        "number": 33,
        "question": "In the context of Bangsamoro security challenges, what does the local term 'rido' refer to?",
        "options": [
            "A. A parliamentary committee within the BARMM government",
            "B. Clan feuds that disrupt local peace and stability",
            "C. A livelihood grant provided to decommissioned combatants",
            "D. The traditional council of pre-colonial Mindanao sultans"
        ],
        "answer": "B. Clan feuds that disrupt local peace and stability"
    },
    {
        "number": 34,
        "question": "What is required to sustain long-term peace and development in the Bangsamoro region after the establishment of BARMM?",
        "options": [
            "A. Relying solely on military force while suspending local governance institutions",
            "B. Full commitment of national and Bangsamoro leaders to implement agreements, backed by public trust, transparency, and inclusive participation",
            "C. Reversing the Bangsamoro Organic Law and returning to centralized Manila administration",
            "D. Excluding rural communities from infrastructure and social service programs"
        ],
        "answer": "B. Full commitment of national and Bangsamoro leaders to implement agreements, backed by public trust, transparency, and inclusive participation"
    },
    {
        "number": 35,
        "question": "Which overarching conclusion is supported by both 'Democracy and Contemporary Challenges' and 'The Bangsamoro Struggle and Peace Process'?",
        "options": [
            "A. Democracy and peace are ongoing processes that require strong institutions, inclusive governance, and active collaboration between the state and citizens.",
            "B. Political transitions like the 1986 EDSA Revolution immediately resolved all socio-economic and regional conflicts in the Philippines.",
            "C. Economic growth alone eliminates the need for accountability, transparency, and peace negotiations.",
            "D. Historical grievances in the Philippines were completely settled prior to the 1987 Constitution."
        ],
        "answer": "A. Democracy and peace are ongoing processes that require strong institutions, inclusive governance, and active collaboration between the state and citizens."
    }
]

# =====================================================================
# REPORTLAB SETUP & PDF GENERATION
# =====================================================================
def generate_exam_pdf(filename="exam_output.pdf", questions=None):
    if questions is None:
        questions = []

    # Document setup - Reduced margins to maximize space
    margin = 20
    doc = BaseDocTemplate(filename, pagesize=letter, 
                          leftMargin=margin, rightMargin=margin, 
                          topMargin=margin, bottomMargin=margin)
    
    # Calculate frame dimensions for two columns
    page_width, page_height = letter
    gutter = 15  # Space between the two columns
    frame_width = (page_width - (2 * margin) - gutter) / 2
    frame_height = page_height - (2 * margin) - 40  # -40 for header space
    
    # Create frames (Left and Right columns)
    frame_left = Frame(margin, margin, frame_width, frame_height, id='col1', 
                       leftPadding=0, bottomPadding=0, rightPadding=0, topPadding=0)
    frame_right = Frame(margin + frame_width + gutter, margin, frame_width, frame_height, id='col2',
                        leftPadding=0, bottomPadding=0, rightPadding=0, topPadding=0)
    
    # Create page template
    page_template = PageTemplate(id='TwoCol', frames=[frame_left, frame_right])
    doc.addPageTemplates([page_template])

    # Styles - Tightened spacing and reduced font sizes slightly
    styles = getSampleStyleSheet()
    
    header_style = ParagraphStyle(
        'HeaderStyle',
        parent=styles['Heading1'],
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        spaceAfter=12
    )
    
    question_style = ParagraphStyle(
        'QuestionStyle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=11,
        spaceAfter=2
    )
    
    option_style = ParagraphStyle(
        'OptionStyle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=11,
        leftIndent=8,
        spaceAfter=0
    )
    
    answer_style = ParagraphStyle(
        'AnswerStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.darkblue,
        leftIndent=8,
        spaceBefore=1,
        spaceAfter=6
    )

    # Build Story (The content flow)
    story = []
    
    # Header formatting
    header_text = f"{EXAM_SUBJECT}<br/>{EXAM_YEAR_LEVEL} &mdash; {EXAM_TERM}<br/>{EXAM_TYPE}"
    story.append(Paragraph(header_text, header_style))
    
    if not questions:
        story.append(Paragraph("No questions provided. Add data to the 'questions_data' list in the script.", styles['Normal']))
    else:
        # Loop through questions and add to story
        for q in questions:
            # Question text
            story.append(Paragraph(f"<b>{q['number']}.</b> {q['question']}", question_style))
            
            # Options
            for option in q['options']:
                story.append(Paragraph(option, option_style))
                
            # Correct Answer
            story.append(Paragraph(f"Correct Answer: {q['answer']}", answer_style))
            story.append(Spacer(1, 2)) # Reduced spacer between questions

    # Build the PDF
    doc.build(story)
    print(f"Successfully generated: {filename}")

if __name__ == "__main__":
    # =================================================================
    # DYNAMIC FILENAME GENERATOR
    # Target Format: RPH_2ndYear_1stTerm_PRE-FINALS.pdf
    # =================================================================
    
    # 1. Subject: Replace spaces with underscores
    safe_subject = EXAM_SUBJECT.strip().replace(" ", "_")
    
    # 2. Year Level: Remove all spaces completely (e.g., "2nd Year" -> "2ndYear")
    safe_year = EXAM_YEAR_LEVEL.strip().replace(" ", "")
    
    # 3. Term: Remove all spaces completely (e.g., "1st Term" -> "1stTerm")
    safe_term = EXAM_TERM.strip().replace(" ", "")
    
    # 4. Exam Type: Just strip extra spaces
    safe_type = EXAM_TYPE.strip()
    
    # Combine them with underscores
    dynamic_filename = f"{safe_subject}_{safe_year}_{safe_term}_{safe_type}.pdf"
    
    # Generate the PDF using the dynamic filename
    generate_exam_pdf(filename=dynamic_filename, questions=questions_data)
