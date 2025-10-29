import streamlit as st
import pdfplumber
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import matplotlib.pyplot as plt
import numpy as np
import mysql.connector
import json
from datetime import datetime
import re

# ==================== CSS STYLING ====================
st.set_page_config(
    page_title="RankItRight",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* Main app styling */
    .stApp {
        background-color: #f8f9fa;
    }
    
    /* Headers */
    h1, h2, h3, h4, h5, h6 {
        color: #2e86ab;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #e8f4f8 !important;
    }
    
    /* Button styling */
    .stButton>button {
        background-color: #2e86ab;
        color: white;
        border-radius: 5px;
        border: none;
        padding: 8px 16px;
        font-weight: 500;
        transition: all 0.3s;
    }
    
    .stButton>button:hover {
        background-color: #1b6ca8;
        color: white;
    }
    
    /* Text input/textarea */
    .stTextInput>div>div>input, .stTextArea>div>div>textarea {
        border: 1px solid #2e86ab;
        border-radius: 4px;
    }
    
    /* File uploader */
    .stFileUploader>div>div>div>button {
        background-color: #2e86ab;
        color: white;
    }
    
    /* HR specific styles */
    .hr-section {
        background-color: #f0f8ff;
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #2e86ab;
        margin-bottom: 1rem;
    }
    
    /* Student specific styles */
    .student-section {
        background-color: #f5fff0;
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #5cb85c;
        margin-bottom: 1rem;
    }
    
    /* Chat messages */
    .stChatMessage {
        border-radius: 10px;
        padding: 12px 15px;
        margin: 5px 0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    
    /* Alert boxes */
    .stAlert {
        border-radius: 8px;
    }
    
    /* Login page styling */
    .login-container {
        max-width: 500px;
        margin: 2rem auto;
        padding: 2rem;
        background-color: white;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    .login-title {
        color: #2e86ab;
        text-align: center;
        margin-bottom: 1.5rem;
    }
    
    /* Dashboard cards */
    .dashboard-card {
        background-color: white;
        border-radius: 8px;
        padding: 1.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
    }
    
    /* Expander styling */
    .stExpander {
        border: 1px solid #e1e4e8;
        border-radius: 8px;
    }
    
    /* Custom divider */
    .custom-divider {
        height: 1px;
        background-color: #e1e4e8;
        margin: 1rem 0;
    }
    
    /* Chatbot styling */
    .chat-container {
        max-height: 500px;
        overflow-y: auto;
        padding: 10px;
        background-color: #f9f9f9;
        border-radius: 10px;
        margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)

# --- Database Configuration ---
DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = "Siddhi16@"
DB_NAME = "rankitright_db2"

def create_connection():
    try:
        mydb = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        return mydb
    except mysql.connector.Error as err:
        st.error(f"Error connecting to database: {err}")
        return None

# --- User Authentication ---
def create_user(username, password, role):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "INSERT INTO Users (Username, Password, Role) VALUES (%s, %s, %s)"
            cursor.execute(sql, (username, password, role))
            mydb.commit()
            st.success("User created successfully!")
            return True
        except mysql.connector.Error as err:
            st.error(f"Error creating user: {err}")
            return False
        finally:
            cursor.close()
            mydb.close()
    return False

def verify_user(username, password):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "SELECT UserID, Role FROM Users WHERE Username = %s AND Password = %s"
            cursor.execute(sql, (username, password))
            result = cursor.fetchone()
            if result:
                return result[0], result[1]
            else:
                return None, None
        except mysql.connector.Error as err:
            st.error(f"Error verifying user: {err}")
            return None, None
        finally:
            cursor.close()
            mydb.close()
    return None, None

def save_hr_ranking_history(user_id, job_description, resumes, scores):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "INSERT INTO HRResumeRankingHistory (UserID, JobDescription, Resumes, Scores) VALUES (%s, %s, %s, %s)"
            cursor.execute(sql, (user_id, job_description, ",".join(resumes), ",".join(map(str, scores))))
            mydb.commit()
            return True
        except mysql.connector.Error as err:
            st.error(f"Error saving HR ranking history: {err}")
            return False
        finally:
            cursor.close()
            mydb.close()
    return False

def save_hr_soft_skill_history(user_id, videos, scores):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "INSERT INTO HRSoftSkillRankingHistory (UserID, Videos, Scores) VALUES (%s, %s, %s)"
            cursor.execute(sql, (user_id, ",".join(videos), json.dumps(scores)))
            mydb.commit()
            return True
        except mysql.connector.Error as err:
            st.error(f"Error saving HR soft skill history: {err}")
            return False
        finally:
            cursor.close()
            mydb.close()
    return False

def save_hr_feedback(user_id, feedback):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "INSERT INTO HRFeedbackHistory (UserID, Feedback) VALUES (%s, %s)"
            cursor.execute(sql, (user_id, feedback))
            mydb.commit()
            return True
        except mysql.connector.Error as err:
            st.error(f"Error saving HR feedback: {err}")
            return False
        finally:
            cursor.close()
            mydb.close()
    return False

def get_hr_ranking_history(user_id):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "SELECT JobDescription, Resumes, Scores, Timestamp FROM HRResumeRankingHistory WHERE UserID = %s ORDER BY Timestamp DESC"
            cursor.execute(sql, (user_id,))
            results = cursor.fetchall()
            return results
        except mysql.connector.Error as err:
            st.error(f"Error fetching HR ranking history: {err}")
            return []
        finally:
            cursor.close()
            mydb.close()
    return []

def get_hr_soft_skill_history(user_id):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "SELECT Videos, Scores, Timestamp FROM HRSoftSkillRankingHistory WHERE UserID = %s ORDER BY Timestamp DESC"
            cursor.execute(sql, (user_id,))
            results = cursor.fetchall()
            return results
        except mysql.connector.Error as err:
            st.error(f"Error fetching HR soft skill history: {err}")
            return []
        finally:
            cursor.close()
            mydb.close()
    return []

def get_hr_feedback_history(user_id):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "SELECT Feedback, Timestamp FROM HRFeedbackHistory WHERE UserID = %s ORDER BY Timestamp DESC"
            cursor.execute(sql, (user_id,))
            results = cursor.fetchall()
            return results
        except mysql.connector.Error as err:
            st.error(f"Error fetching HR feedback history: {err}")
            return []
        finally:
            cursor.close()
            mydb.close()
    return []

def save_student_resume_check_history(user_id, filename, suggestions):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "INSERT INTO StudentResumeCheckHistory (UserID, Filename, Suggestions) VALUES (%s, %s, %s)"
            cursor.execute(sql, (user_id, filename, ",".join(suggestions)))
            mydb.commit()
            return True
        except mysql.connector.Error as err:
            st.error(f"Error saving student resume check history: {err}")
            return False
        finally:
            cursor.close()
            mydb.close()
    return False

def get_student_resume_check_history(user_id):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "SELECT Filename, Suggestions, Timestamp FROM StudentResumeCheckHistory WHERE UserID = %s ORDER BY Timestamp DESC"
            cursor.execute(sql, (user_id,))
            results = cursor.fetchall()
            return results
        except mysql.connector.Error as err:
            st.error(f"Error fetching student resume check history: {err}")
            return []
        finally:
            cursor.close()
            mydb.close()
    return []

def save_student_feedback(user_id, feedback):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "INSERT INTO StudentFeedbackHistory (UserID, Feedback) VALUES (%s, %s)"
            cursor.execute(sql, (user_id, feedback))
            mydb.commit()
            return True
        except mysql.connector.Error as err:
            st.error(f"Error saving student feedback: {err}")
            return False
        finally:
            cursor.close()
            mydb.close()
    return False

def get_student_feedback_history(user_id):
    mydb = create_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            sql = "SELECT Feedback, Timestamp FROM StudentFeedbackHistory WHERE UserID = %s ORDER BY Timestamp DESC"
            cursor.execute(sql, (user_id,))
            results = cursor.fetchall()
            return results
        except mysql.connector.Error as err:
            st.error(f"Error fetching student feedback history: {err}")
            return []
        finally:
            cursor.close()
            mydb.close()
    return []

# --- HR Code ---
def extract_text_from_pdf_hr(file):
    text = ""
    try:
        with pdfplumber.open(file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text
                else:
                    st.warning(f"No text found on page {page.page_number} of {file.name} (HR).")
    except Exception as e:
        st.error(f"Error reading {file.name} (HR): {e}")
    return text

def rank_resumes_hr(job_description, resumes):
    documents = [job_description] + resumes
    vectorizer = TfidfVectorizer().fit_transform(documents)
    vectors = vectorizer.toarray()
    job_description_vector = vectors[0]
    resume_vectors = vectors[1:]
    cosine_similarities = cosine_similarity([job_description_vector], resume_vectors).flatten()
    return cosine_similarities

def hr_resume_ranking_app(user_id):
    st.subheader("Resume Ranking")
    job_description = st.text_area("Enter the job description for HR", height=200)
    uploaded_files = st.file_uploader("Upload PDF resumes for ranking", type=["pdf"], accept_multiple_files=True)

    if uploaded_files and job_description:
        resumes_text = []
        resume_names = [file.name for file in uploaded_files]
        with st.spinner("Processing resumes..."):
            for file in uploaded_files:
                try:
                    text = extract_text_from_pdf_hr(file)
                    resumes_text.append(text)
                except Exception as e:
                    st.error(f"Error extracting text from {file.name}: {e}")
                    return

            if resumes_text:
                scores = rank_resumes_hr(job_description, resumes_text)
                ranked_indices = scores.argsort()[::-1]
                ranked_scores = scores[ranked_indices]
                ranked_names = [resume_names[i] for i in ranked_indices]

                results_df = pd.DataFrame({
                    "Resume": ranked_names,
                    "Score": ranked_scores.round(2)
                })

                st.success("Resumes ranked successfully!")
                st.subheader("Ranking Results")
                st.dataframe(results_df, use_container_width=True)

                fig, ax = plt.subplots()
                ax.pie(ranked_scores, labels=ranked_names, autopct='%1.1f%%', startangle=90)
                ax.axis('equal')
                st.pyplot(fig)

                save_hr_ranking_history(user_id, job_description, resume_names, ranked_scores.tolist())

    elif uploaded_files:
        st.warning("Please enter a job description to rank the resumes.")
    elif job_description:
        st.warning("Please upload resumes to perform ranking.")
    else:
        st.info("Upload resumes and enter a job description to see the ranking.")

def hr_soft_skill_ranking_app(user_id):
    st.subheader("Soft Skill Ranking")
    st.info("Upload interview videos for analysis based on communication, tone, and confidence.")
    uploaded_videos = st.file_uploader("Upload Video files for soft skill analysis", type=["mp4", "avi", "mov"],
                                         accept_multiple_files=True)

    if uploaded_videos:
        st.info("Note: Soft skill analysis is a complex task and this is a simplified simulation.")
        with st.spinner("Analyzing videos..."):
            video_names = [video.name for video in uploaded_videos]
            communication_scores = np.random.uniform(0.6, 0.95, len(uploaded_videos)).round(2)
            tone_scores = np.random.uniform(0.55, 0.9, len(uploaded_videos)).round(2)
            confidence_scores = np.random.uniform(0.7, 1.0, len(uploaded_videos)).round(2)

            results_df = pd.DataFrame({
                "Video Name": video_names,
                "Communication": communication_scores,
                "Tone": tone_scores,
                "Confidence": confidence_scores
            })
            results_df['Combined Score'] = ((communication_scores + tone_scores + confidence_scores) / 3).round(2)
            ranked_results = results_df.sort_values(by='Combined Score', ascending=False).reset_index(drop=True)
            ranked_results.index += 1

            st.success("Soft skill analysis complete!")
            st.subheader("Soft Skill Ranking Results")
            st.dataframe(ranked_results, use_container_width=True)

            st.subheader("Detailed Scores")
            st.bar_chart(ranked_results.set_index("Video Name")[["Communication", "Tone", "Confidence"]])

            scores_data = ranked_results[['Video Name', 'Communication', 'Tone', 'Confidence', 'Combined Score']].to_dict('records')
            save_hr_soft_skill_history(user_id, video_names, scores_data)
    else:
        st.info("Upload interview videos to analyze soft skills.")

def hr_feedback_app(user_id):
    st.subheader("Feedback")
    feedback = st.text_area("Please provide your feedback here:", height=150)
    if st.button("Submit Feedback", key="hr_submit_feedback", use_container_width=True):
        if feedback:
            if save_hr_feedback(user_id, feedback):
                st.success("Thank you for your feedback!")
                st.session_state["hr_feedback_submitted"] = True
            else:
                st.error("Failed to submit feedback.")
        else:
            st.error("Please enter your feedback before submitting.")

    if "hr_feedback_submitted" in st.session_state and st.session_state["hr_feedback_submitted"]:
        st.balloons()
        del st.session_state["hr_feedback_submitted"]

def hr_manage_history_app(user_id):
    st.subheader("Manage History")

    with st.expander("Resume Ranking History", expanded=True):
        ranking_history = get_hr_ranking_history(user_id)
        if ranking_history:
            simplified_history = []
            for jd, resumes_str, scores_str, timestamp in ranking_history:
                resumes = resumes_str.split(',')
                scores = [float(s) for s in scores_str.split(',')] if scores_str else []
                simplified_history.append({
                    "Action": "Resume Ranking",
                    "Job Description": jd[:50] + "...",
                    "Resumes": ", ".join(resumes),
                    "Avg. Score": f"{np.mean(scores).round(2):.2f}" if scores else "N/A",
                    "Timestamp": timestamp
                })
            if simplified_history:
                history_df = pd.DataFrame(simplified_history)
                history_df.index += 1
                st.dataframe(history_df, use_container_width=True)
            else:
                st.info("No resume ranking history available.")
        else:
            st.info("No resume ranking history available.")

    with st.expander("Soft Skill Ranking History", expanded=True):
        soft_skill_history = get_hr_soft_skill_history(user_id)
        if soft_skill_history:
            simplified_history = []
            for videos_str, scores_json, timestamp in soft_skill_history:
                videos = videos_str.split(',')
                scores = json.loads(scores_json) if scores_json else []
                avg_combined_score = np.mean([rec['Combined Score'] for rec in scores] or [0]).round(2) if scores else "N/A"
                simplified_history.append({
                    "Action": "Soft Skill Ranking",
                    "Videos": ", ".join(videos),
                    "Avg. Combined Score": avg_combined_score,
                    "Timestamp": timestamp
                })
            if simplified_history:
                history_df = pd.DataFrame(simplified_history)
                history_df.index += 1
                st.dataframe(history_df, use_container_width=True)
            else:
                st.info("No soft skill ranking history available.")
        else:
            st.info("No soft skill ranking history available.")

    with st.expander("Feedback History", expanded=True):
        feedback_history = get_hr_feedback_history(user_id)
        if feedback_history:
            feedback_df = pd.DataFrame(feedback_history, columns=["Feedback", "Timestamp"])
            feedback_df.index += 1
            st.dataframe(feedback_df, use_container_width=True)
        else:
            st.info("No feedback history available.")

# --- Advanced Chatbot Implementation ---
def get_chatbot_response(user_role, message):
    """
    Get appropriate chatbot response based on user role and message
    """
    message_lower = message.lower()
    
    # HR-specific responses
    if user_role == "HR Professional":
        # Resume screening questions
        if any(word in message_lower for word in ["resume", "cv", "curriculum vitae", "screening"]):
            if any(word in message_lower for word in ["improve", "better", "enhance"]):
                return "To improve resume screening:\n\n1. **Create a detailed job description** with specific skills and qualifications\n2. **Use our ranking system** to objectively compare candidates\n3. **Look for quantifiable achievements** rather than just responsibilities\n4. **Check for relevant certifications** and education\n5. **Consider cultural fit** by looking at interests and volunteer work\n\nOur platform uses TF-IDF and cosine similarity to match resumes with job descriptions, ensuring an unbiased screening process."
            
            elif any(word in message_lower for word in ["what", "how", "process"]):
                return "Our resume screening process works as follows:\n\n1. **Text Extraction**: We extract text from uploaded PDF resumes\n2. **TF-IDF Vectorization**: Convert both job description and resumes into numerical vectors\n3. **Cosine Similarity**: Calculate how closely each resume matches the job description\n4. **Ranking**: Resumes are ranked based on their similarity scores (0-1 scale)\n\nThis automated process reduces bias and ensures candidates are evaluated based on relevant qualifications and experience."
            
            else:
                return "For resume screening, I recommend:\n\n- **Focus on key skills** that match your job description\n- **Look for relevant experience** with specific accomplishments\n- **Check educational background** and certifications\n- **Consider using our ranking tool** for objective comparison\n- **Pay attention to gaps** in employment history\n\nOur platform's ranking system uses AI-powered analysis to help you identify the most qualified candidates efficiently."
        
        # Interview and candidate assessment questions
        elif any(word in message_lower for word in ["interview", "candidate", "assess", "evaluate"]):
            if any(word in message_lower for word in ["question", "ask"]):
                return "Great interview questions to assess candidates:\n\n**Technical Skills:**\n- 'Walk me through your most challenging project and your role in it'\n- 'How do you stay updated with industry trends?'\n- 'Describe your approach to [specific task relevant to role]'\n\n**Behavioral Questions:**\n- 'Tell me about a time you faced a difficult problem and how you solved it'\n- 'Describe a situation where you had to work with a difficult team member'\n- 'How do you handle tight deadlines or multiple priorities?'\n\n**Cultural Fit:**\n- 'What kind of work environment do you thrive in?'\n- 'What motivates you to do your best work?'\n- 'Where do you see yourself in 3-5 years?'"
            
            elif any(word in message_lower for word in ["soft skill", "communication", "behavior"]):
                return "Assessing soft skills in interviews:\n\n**Communication Skills:**\n- Listen for clarity and conciseness in responses\n- Note ability to explain complex concepts simply\n- Observe non-verbal communication and active listening\n\n**Problem-Solving Ability:**\n- Present hypothetical scenarios relevant to the role\n- Ask about past challenges and solutions implemented\n- Evaluate logical thinking process\n\n**Teamwork & Collaboration:**\n- Ask about experiences working in teams\n- Inquire about conflict resolution approaches\n- Look for examples of supporting colleagues\n\n**Adaptability:**\n- Discuss how they've handled change or uncertainty\n- Ask about learning new skills quickly\n- Inquire about feedback reception and implementation"
            
            else:
                return "For candidate assessment, consider these strategies:\n\n1. **Structured Interviews**: Ask the same questions to all candidates for fair comparison\n2. **Behavioral Questions**: Focus on past behavior as predictor of future performance\n3. **Skills Assessment**: Include practical tests or assignments relevant to the role\n4. **Multiple Interviewers**: Involve different team members to get diverse perspectives\n5. **Rating System**: Use a consistent scoring method for all candidates\n\nOur soft skill analysis tool can help evaluate communication, tone, and confidence from interview videos."
        
        # Hiring process questions
        elif any(word in message_lower for word in ["hire", "hiring", "recruitment", "process"]):
            return "An effective hiring process typically includes these stages:\n\n1. **Job Analysis & Description**: Clearly define role requirements and expectations\n2. **Sourcing Candidates**: Use multiple channels (job boards, referrals, social media)\n3. **Screening & Shortlisting**: Review applications and select candidates for interviews\n4. **Interviews**: Conduct multiple rounds (phone screen, technical, cultural fit)\n5. **Assessment**: Use skills tests, assignments, or case studies\n6. **Reference Checks**: Verify candidate background and performance\n7. **Decision & Offer**: Select the best candidate and extend an offer\n8. **Onboarding**: Welcome new hire and integrate them into the team\n\nOur platform supports stages 3-5 with resume ranking and soft skill analysis tools."
        
        # Ranking and scoring questions
        elif any(word in message_lower for word in ["rank", "ranking", "score", "algorithm"]):
            return "Our ranking algorithm works as follows:\n\n**Technical Process:**\n1. **Text Extraction**: We extract text from PDF resumes\n2. **TF-IDF Vectorization**: Convert text to numerical representations that weight important words higher\n3. **Cosine Similarity**: Measure the angle between job description and resume vectors\n4. **Scoring**: Generate a similarity score from 0 (no match) to 1 (perfect match)\n\n**What makes our system effective:**\n- Focuses on relevant keywords and phrases\n- Considers the context of skills and experience\n- Reduces bias by using objective metrics\n- Provides consistent evaluation across all candidates\n\nScores above 0.7 indicate strong matches, while scores below 0.3 suggest poor alignment with the job requirements."
        
        # General HR help
        elif any(word in message_lower for word in ["help", "support", "guide", "how to"]):
            return "I can help you with various HR functions:\n\n**Resume Screening:**\n- How to create effective job descriptions\n- Techniques for identifying the best candidates\n- Using our ranking system effectively\n\n**Interviewing:**\n- Question development and interviewing techniques\n- Assessing soft skills and cultural fit\n- Evaluating technical capabilities\n\n**Hiring Process:**\n- Streamlining your recruitment workflow\n- Reducing bias in hiring decisions\n- Onboarding best practices\n\n**Using Our Platform:**\n- Uploading and analyzing resumes\n- Interpreting ranking scores\n- Utilizing soft skill assessment features\n\nWhat specific area would you like assistance with?"
    
    # Student-specific responses
    elif user_role == "Student":
        # Resume building questions
        if any(word in message_lower for word in ["resume", "cv", "curriculum vitae"]):
            if any(word in message_lower for word in ["create", "make", "build", "write"]):
                return "To create an effective resume:\n\n**Essential Sections:**\n1. **Contact Information**: Full name, phone, email, LinkedIn profile\n2. **Professional Summary**: 3-4 sentence overview of your skills and goals\n3. **Education**: Degree, institution, graduation date, relevant coursework\n4. **Experience**: Company, position, dates, and bullet points with achievements\n5. **Skills**: Technical and soft skills relevant to your target roles\n6. **Projects**: Academic, personal, or professional projects with descriptions\n\n**Pro Tips:**\n- Use action verbs (developed, managed, implemented, etc.)\n- Quantify achievements (increased efficiency by 20%, managed $50K budget)\n- Tailor your resume for each specific job application\n- Keep it to 1 page if you have less than 10 years of experience\n- Use our resume checker tool to identify areas for improvement"
            
            elif any(word in message_lower for word in ["template", "format", "layout"]):
                return "Recommended resume formats:\n\n**Chronological (Most Common):**\n- Lists work experience in reverse chronological order\n- Best for those with consistent work history\n- Highlights career progression\n\n**Functional (Skills-Based):**\n- Focuses on skills and achievements rather than timeline\n- Good for career changers or those with employment gaps\n- Emphasizes transferable skills\n\n**Combination:**\n- Mix of chronological and functional formats\n- Highlights relevant skills while providing work history\n- Good for experienced professionals\n\n**Key Design Principles:**\n- Clean, professional layout with ample white space\n- Consistent formatting and font usage\n- Clear section headings\n- Easy-to-scan bullet points\n- Save as PDF to preserve formatting"
            
            else:
                return "For resume improvement, focus on:\n\n**Content Quality:**\n- Use strong action verbs to start each bullet point\n- Quantify achievements with numbers, percentages, or dollar amounts\n- Include relevant keywords from job descriptions\n- Highlight transferable skills\n\n**Technical Elements:**\n- Keep length to 1-2 pages maximum\n- Use a clean, professional font (10-12pt)\n- Ensure consistent formatting throughout\n- Save as PDF for distribution\n\n**Common Mistakes to Avoid:**\n- Spelling or grammatical errors\n- Including irrelevant personal information\n- Using unprofessional email addresses\n- Listing duties instead of accomplishments\n- Being too vague or generic\n\nUse our resume checker tool to get personalized suggestions for improvement."
        
        # Interview preparation questions
        elif any(word in message_lower for word in ["interview", "prepare", "tips", "questions"]):
            if any(word in message_lower for word in ["answer", "respond", "common questions"]):
                return "Common interview questions and how to answer them:\n\n**'Tell me about yourself':**\n- Keep it professional (2-3 minutes)\n- Highlight relevant education, experience, and skills\n- Connect your background to the role\n- End with why you're interested in this position\n\n**'What are your strengths?':**\n- Choose 3-4 relevant strengths\n- Provide specific examples of how you've used them\n- Relate them to the job requirements\n\n**'What are your weaknesses?':**\n- Choose a real but minor weakness\n- Show how you're working to improve it\n- Avoid clichés or deal-breaker weaknesses\n\n**'Why do you want to work here?':**\n- Research the company beforehand\n- Mention specific things that appeal to you\n- Connect your skills to their needs\n\n**'Where do you see yourself in 5 years?':**\n- Show ambition but also realistic planning\n- Align your goals with company growth opportunities\n- Demonstrate commitment to the field"
            
            elif any(word in message_lower for word in ["technical", "case study", "assignment"]):
                return "Preparing for technical interviews:\n\n**Before the Interview:**\n- Review fundamental concepts in your field\n- Practice coding problems (if applicable)\n- Study the company's products/services\n- Prepare examples of your technical projects\n\n**During Technical Questions:**\n- Think aloud to show your problem-solving process\n- Ask clarifying questions if needed\n- Break complex problems into smaller parts\n- Consider edge cases and test your solution\n- Don't be afraid to say 'I don't know' but follow with how you'd find out\n\n**Common Technical Areas:**\n- Data structures and algorithms (for software roles)\n- Domain-specific knowledge\n- System design principles\n- Problem-solving approaches\n- Tools and technologies listed in the job description"
            
            else:
                return "Comprehensive interview preparation:\n\n**Research Phase:**\n- Study the company website, products, and recent news\n- Review the job description thoroughly\n- Research interviewers on LinkedIn\n- Understand the company culture and values\n\n**Practice Phase:**\n- Prepare answers to common questions\n- Practice with mock interviews\n- Develop questions to ask the interviewer\n- Plan your interview attire\n\n**Logistics:**\n- Confirm time, date, and location (or video link)\n- Plan your route and arrival time\n- Prepare copies of your resume and references\n- Charge your devices and test technology\n\n**Day of Interview:**\n- Arrive 10-15 minutes early\n- Bring notebook and pen\n- Maintain positive body language\n- Send thank you notes within 24 hours"
        
        # Skill development questions
        elif any(word in message_lower for word in ["skill", "develop", "improve", "learn"]):
            return "Effective skill development strategies:\n\n**Identifying Skills to Develop:**\n- Analyze job descriptions for your target roles\n- Identify gaps between your current skills and requirements\n- Prioritize skills with highest demand in your field\n- Consider both technical and soft skills\n\n**Learning Resources:**\n- Online courses (Coursera, Udemy, edX, LinkedIn Learning)\n- Tutorials and documentation for specific technologies\n- Books and industry publications\n- Professional certifications\n- YouTube channels and podcasts\n\n**Practical Application:**\n- Work on personal projects to apply new skills\n- Contribute to open source projects\n- Freelance or volunteer opportunities\n- Practice regularly to build proficiency\n\n**Tracking Progress:**\n- Set specific, measurable goals\n- Create a learning schedule\n- Build a portfolio of your work\n- Seek feedback from mentors or peers"
        
        # Job search questions
        elif any(word in message_lower for word in ["job", "search", "career", "apply"]):
            return "Effective job search strategies:\n\n**Where to Look:**\n- Company career pages (for target employers)\n- Job boards (Indeed, LinkedIn, Glassdoor, Monster)\n- Professional networking sites (LinkedIn)\n- University career services\n- Industry-specific job sites\n- Recruitment agencies\n\n**Application Process:**\n- Tailor your resume and cover letter for each application\n- Apply within the first 48 hours of posting\n- Follow application instructions carefully\n- Keep track of applications in a spreadsheet\n\n**Networking:**\n- Attend industry events and career fairs\n- Connect with professionals on LinkedIn\n- Request informational interviews\n- Leverage alumni networks\n\n**Staying Organized:**\n- Set daily or weekly application goals\n- Follow up on applications after 1-2 weeks\n- Prepare for interviews even before getting calls\n- Don't get discouraged by rejection - it's part of the process"
        
        # General student help
        elif any(word in message_lower for word in ["help", "support", "guide", "how to"]):
            return "I can help you with various career development topics:\n\n**Resume Development:**\n- Creating effective resumes and cover letters\n- Formatting and content optimization\n- Tailoring applications for specific roles\n\n**Interview Preparation:**\n- Common questions and how to answer them\n- Technical interview strategies\n- Behavioral interview techniques\n\n**Skill Development:**\n- Identifying in-demand skills\n- Learning resources and strategies\n- Building a professional portfolio\n\n**Job Search Strategies:**\n- Where to find opportunities\n- Application best practices\n- Networking techniques\n\n**Career Planning:**\n- Exploring different career paths\n- Setting professional goals\n- Navigating career transitions\n\nWhat specific area would you like assistance with?"
    
    # General responses for both roles
    if any(word in message_lower for word in ["hello", "hi", "hey", "greetings"]):
        return f"Hello! I'm your RankItRight assistant. How can I help you with your {user_role.lower()} needs today?"
    
    elif any(word in message_lower for word in ["thank", "thanks", "appreciate"]):
        return "You're welcome! I'm glad I could help. Is there anything else you'd like to know about resume analysis, interviews, or career development?"
    
    elif any(word in message_lower for word in ["bye", "goodbye", "see you", "farewell"]):
        return "Goodbye! Feel free to return if you have more questions about recruitment, resume building, or career development. Good luck with your endeavors!"
    
    # Default response for unrecognized queries
    return f"I'm a specialized assistant for {user_role.lower()}s. I can help with questions related to resume analysis, interviews, and career development. Could you please rephrase your question or ask about something within these areas? For example, you could ask about resume tips, interview preparation, or how to use our ranking tools."

def hr_chatbot_app():
    st.subheader("HR Chatbot Assistant")
    st.info("Ask me questions about resume screening, candidate evaluation, recruitment best practices, or using our platform.")
    
    # Initialize chat history
    if "hr_chat_history" not in st.session_state:
        st.session_state.hr_chat_history = [{"role": "assistant", "content": "Hello! I'm your HR assistant. I can help with resume screening, candidate evaluation, interview techniques, and using our platform tools. What would you like to know?"}]
    
    # Display chat messages
    chat_container = st.container()
    with chat_container:
        for message in st.session_state.hr_chat_history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
    
    # Process user input
    if prompt := st.chat_input("Ask a question about HR practices..."):
        # Add user message to chat history
        st.session_state.hr_chat_history.append({"role": "user", "content": prompt})
        
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Generate and display assistant response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = get_chatbot_response("HR Professional", prompt)
                st.markdown(response)
        
        # Add assistant response to chat history
        st.session_state.hr_chat_history.append({"role": "assistant", "content": response})
        
        # Rerun to update the chat display
        st.rerun()

def student_chatbot_app():
    st.subheader("Student Chatbot Assistant")
    st.info("Ask me questions about resume building, interview preparation, skill development, job search strategies, or using our platform.")
    
    # Initialize chat history
    if "student_chat_history" not in st.session_state:
        st.session_state.student_chat_history = [{"role": "assistant", "content": "Hello! I'm your career assistant. I can help with resume building, interview preparation, skill development, and job search strategies. What would you like to know?"}]
    
    # Display chat messages
    chat_container = st.container()
    with chat_container:
        for message in st.session_state.student_chat_history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
    
    # Process user input
    if prompt := st.chat_input("Ask a question about career development..."):
        # Add user message to chat history
        st.session_state.student_chat_history.append({"role": "user", "content": prompt})
        
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Generate and display assistant response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = get_chatbot_response("Student", prompt)
                st.markdown(response)
        
        # Add assistant response to chat history
        st.session_state.student_chat_history.append({"role": "assistant", "content": response})
        
        # Rerun to update the chat display
        st.rerun()

# --- Student Code ---
def extract_text_from_pdf_student(file):
    text = ""
    try:
        with pdfplumber.open(file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text
                else:
                    st.warning(f"No text found on page {page.page_number} of {file.name} (Student).")
    except Exception as e:
        st.error(f"Error reading {file.name} (Student): {e}")
    return text

def evaluate_resume_student(text):
    suggestions = []
    text_lower = text.lower()
    if len(text.split()) < 150:
        suggestions.append("Consider adding more detail to your resume. Aim for at least 200-300 words to adequately showcase your experience.")
    if "skills" not in text_lower and "technical proficiencies" not in text_lower:
        suggestions.append("Include a 'Skills' or 'Technical Proficiencies' section to highlight your abilities.")
    if "experience" not in text_lower and "professional history" not in text_lower:
        suggestions.append("Add an 'Experience' or 'Professional History' section detailing your roles and responsibilities.")
    if "education" not in text_lower and "academic background" not in text_lower:
        suggestions.append("Include an 'Education' or 'Academic Background' section with your degrees and institutions.")
    lines = text.splitlines()
    non_empty_lines = [line for line in lines if line.strip()]
    if len(non_empty_lines) < 10:
        suggestions.append("Your resume appears to be quite brief; consider elaborating on your experiences and skills.")
    if "objective" not in text_lower and "summary" not in text_lower and "profile" not in text_lower:
        suggestions.append("Consider adding a brief 'Objective', 'Summary', or 'Profile' at the beginning to highlight your career goals.")
    if not any(char in text for char in "@.") or "phone" not in text_lower and "mobile" not in text_lower:
        suggestions.append("Ensure your contact information (email and phone number) is clearly visible at the top of your resume.")
    if any(word in text_lower for word in
            ["internship", "intern", "volunteer", "project", "contribution"]):
        suggestions.append(
            "Highlight your internships, volunteer work, projects, and key contributions with specific details and quantifiable results.")
    if "certification" not in text_lower and "certificates" not in text_lower and "licensure" not in text_lower:
        suggestions.append("Consider adding a 'Certifications' or 'Licensure' section if applicable to showcase specialized qualifications.")
    if any(skill in text_lower for skill in ["microsoft word", "excel", "powerpoint"]):
        suggestions.append("List specific software proficiencies with your skill level rather than just mentioning broad terms.")
    if len([word for word in text.split() if word.isupper() and len(word) > 3]) > 10:
        suggestions.append("Review your use of excessive capitalization, which can appear unprofessional.")
    if text.count('.') < 5:
        suggestions.append("Ensure your descriptions use proper sentence structure with appropriate punctuation.")
    return suggestions

def student_resume_checker_app(user_id):
    st.subheader("Resume Checker")
    uploaded_file = st.file_uploader("Upload your PDF resume for checking", type=["pdf"], accept_multiple_files=False)

    if uploaded_file:
        with st.spinner("Analyzing your resume..."):
            text = extract_text_from_pdf_student(uploaded_file)
            if text:
                suggestions = evaluate_resume_student(text)

                st.subheader("Analysis Results")
                if suggestions:
                    st.warning("The following suggestions can help improve your resume:")
                    for i, suggestion in enumerate(suggestions):
                        st.markdown(f"- {i + 1}. {suggestion}")
                else:
                    st.success("Your resume looks well-structured based on our current checks!")

                save_student_resume_check_history(user_id, uploaded_file.name, suggestions)
    else:
        st.info("Upload your resume to get improvement suggestions.")

def student_feedback_app(user_id):
    st.subheader("Feedback")
    feedback = st.text_area("Please provide your feedback on the RankItRight platform:", height=150)
    if st.button("Submit Feedback", key="student_submit_feedback", use_container_width=True):
        if feedback:
            if save_student_feedback(user_id, feedback):
                st.success("Thank you for your feedback! We appreciate your input.")
                st.session_state["student_feedback_submitted"] = True
            else:
                st.error("Failed to submit feedback.")
        else:
            st.error("Please enter your feedback before submitting.")

    if "student_feedback_submitted" in st.session_state and st.session_state["student_feedback_submitted"]:
        st.balloons()
        del st.session_state["student_feedback_submitted"]

def student_manage_history_app(user_id):
    st.subheader("Manage History")

    with st.expander("Action History", expanded=True):
        resume_check_history = get_student_resume_check_history(user_id)
        if resume_check_history:
            history_df = pd.DataFrame(resume_check_history, columns=["Filename", "Suggestions", "Timestamp"])
            history_df.index += 1
            st.dataframe(history_df, use_container_width=True)
        else:
            st.info("No resume check history available.")

    with st.expander("Feedback History", expanded=True):
        feedback_history = get_student_feedback_history(user_id)
        if feedback_history:
            feedback_df = pd.DataFrame(feedback_history, columns=["Feedback", "Timestamp"])
            feedback_df.index += 1
            st.dataframe(feedback_df, use_container_width=True)
        else:
            st.info("No feedback history available.")

def student_app(user_id, show_page):
    st.header("Student Dashboard")
    st.sidebar.subheader("Navigation")
    if st.sidebar.button("Resume Checker", key="student_resume_checker_btn", use_container_width=True):
        show_page("student_resume_checker")
    if st.sidebar.button("Chatbot Assistant", key="student_chatbot_btn", use_container_width=True):
        show_page("student_chatbot")
    if st.sidebar.button("Feedback", key="student_feedback_btn", use_container_width=True):
        show_page("student_feedback")
    if st.sidebar.button("Manage History", key="student_manage_history_btn", use_container_width=True):
        show_page("student_manage_history")

    st.markdown("---")
    st.markdown("### Student Dashboard Actions")

    if st.session_state.student_current_page == "student_resume_checker":
        student_resume_checker_app(user_id)
    elif st.session_state.student_current_page == "student_chatbot":
        student_chatbot_app()
    elif st.session_state.student_current_page == "student_feedback":
        student_feedback_app(user_id)
    elif st.session_state.student_current_page == "student_manage_history":
        student_manage_history_app(user_id)
    elif st.session_state.student_current_page is None:
        st.info("Welcome to the Student Dashboard! Use the sidebar to navigate.")
        show_page("student_resume_checker")  # Set a default page

def hr_app(user_id, show_page):
    st.header("HR Professional Dashboard")
    st.sidebar.subheader("Navigation")
    if st.sidebar.button("Resume Ranking", key="hr_resume_ranking_btn", use_container_width=True):
        show_page("hr_resume_ranking")
    if st.sidebar.button("Soft Skill Ranking", key="hr_soft_skill_ranking_btn", use_container_width=True):
        show_page("hr_soft_skill_ranking")
    if st.sidebar.button("Chatbot Assistant", key="hr_chatbot_btn", use_container_width=True):
        show_page("hr_chatbot")
    if st.sidebar.button("Feedback", key="hr_feedback_btn", use_container_width=True):
        show_page("hr_feedback")
    if st.sidebar.button("Manage History", key="hr_manage_history_btn", use_container_width=True):
        show_page("hr_manage_history")

    st.markdown("---")
    st.markdown("### HR Dashboard Actions")

    if st.session_state.hr_current_page == "hr_resume_ranking":
        hr_resume_ranking_app(user_id)
    elif st.session_state.hr_current_page == "hr_soft_skill_ranking":
        hr_soft_skill_ranking_app(user_id)
    elif st.session_state.hr_current_page == "hr_chatbot":
        hr_chatbot_app()
    elif st.session_state.hr_current_page == "hr_feedback":
        hr_feedback_app(user_id)
    elif st.session_state.hr_current_page == "hr_manage_history":
        hr_manage_history_app(user_id)
    elif st.session_state.hr_current_page is None:
        st.info("Welcome to the HR Professional Dashboard! Use the sidebar to navigate.")
        show_page("hr_resume_ranking")  # Set a default page

# --- Main App with Login and Role Selection ---
st.title("RankItRight")

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
if "role" not in st.session_state:
    st.session_state["role"] = None
if "user_id" not in st.session_state:
    st.session_state["user_id"] = None
if "hr_current_page" not in st.session_state:
    st.session_state["hr_current_page"] = None
if "student_current_page" not in st.session_state:
    st.session_state["student_current_page"] = None

def show_hr_page(page_name):
    st.session_state.hr_current_page = page_name

def show_student_page(page_name):
    st.session_state.student_current_page = page_name

def login_page():
    st.subheader("Login")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    roles = ["HR Professional", "Student"]
    selected_role = st.selectbox("Select your role", roles)

    if st.button("Login", use_container_width=True):
        if username and password:
            user_id, role = verify_user(username, password)
            if user_id:
                st.session_state["logged_in"] = True
                st.session_state["role"] = role
                st.session_state["user_id"] = user_id
                st.success(f"Logged in as {role}!")
                if role == "HR Professional":
                    st.session_state.hr_current_page = "hr_resume_ranking"  # Default HR page
                elif role == "Student":
                    st.session_state.student_current_page = "student_resume_checker"  # Default Student page
                st.rerun()
            else:
                st.error("Invalid username or password.")
        else:
            st.error("Please enter username and password.")

    st.markdown("---")
    st.subheader("Create Account")
    new_username = st.text_input("New Username")
    new_password = st.text_input("New Password", type="password")
    new_role = st.selectbox("Select your role", roles, key="new_role")
    if st.button("Create Account", key="create_account_btn", use_container_width=True):
        if new_username and new_password:
            create_user(new_username, new_password, new_role)
        else:
            st.error("Please enter a username and password for the new account.")

if not st.session_state["logged_in"]:
    login_page()
else:
    if st.button("Logout", key="main_logout_btn", use_container_width=True):
        st.session_state["logged_in"] = False
        st.session_state["role"] = None
        st.session_state["user_id"] = None
        st.session_state.hr_current_page = None
        st.session_state.student_current_page = None
        st.rerun()

    if st.session_state["role"] == "HR Professional":
        hr_app(st.session_state["user_id"], show_hr_page)
    elif st.session_state["role"] == "Student":
        student_app(st.session_state["user_id"], show_student_page)