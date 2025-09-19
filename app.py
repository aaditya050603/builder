import os
import sys
import requests
import subprocess
import tempfile
import uuid
from dotenv import load_dotenv

# ---------- Load ENV ----------
def get_env_var(key):
    load_dotenv()
    return os.getenv(key)

# ---------- Collect User Input ----------
def get_user_input():
    print("\n=== Enter your details for the resume ===")
    name = input("Full Name: ")
    email = input("Email: ")
    phone = input("Phone: ")
    linkedin = input("LinkedIn URL: ")
    github = input("GitHub URL: ")
    education = input("Education (e.g., Degree, University, Years, CGPA): ")

    skills_prog = input("Programming Skills (comma separated): ")
    skills_lib = input("Libraries/Frameworks (comma separated): ")
    skills_tools = input("Tools (comma separated): ")
    skills_concepts = input("Concepts (comma separated): ")

    # Projects
    projects = []
    num_projects = int(input("Number of Projects: "))
    for i in range(num_projects):
        print(f"\n--- Project {i+1} ---")
        title = input("  Title: ")
        tech = input("  Tech Stack: ")
        year = input("  Year: ")
        desc = input("  Brief Description: ")
        contrib = input("  Key Contribution/Result: ")
        projects.append({
            "title": title, "tech": tech, "year": year, "desc": desc, "contrib": contrib
        })

    # Certifications
    certifications = []
    num_certs = int(input("\nNumber of Certifications: "))
    for i in range(num_certs):
        cert = input(f"  Certification {i+1} (Name -- Organization): ")
        certifications.append(cert)

    soft_skills = input("Soft Skills (comma separated): ")
    summary = input("\nProfessional Summary: ")

    return {
        "name": name,
        "email": email,
        "phone": phone,
        "linkedin": linkedin,
        "github": github,
        "education": education,
        "skills_prog": skills_prog,
        "skills_lib": skills_lib,
        "skills_tools": skills_tools,
        "skills_concepts": skills_concepts,
        "projects": projects,
        "certifications": certifications,
        "soft_skills": soft_skills,
        "summary": summary
    }

# ---------- Gemini Enhancement ----------
def enhance_with_gemini(api_key, section, prompt):
    url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash-latest:generateContent?key={api_key}"
    headers = {"Content-Type": "application/json"}
    data = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        response = requests.post(url, json=data, headers=headers, timeout=20)
        response.raise_for_status()
        result = response.json()
        return result["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print(f"[Error: Gemini API] {e}")
        return section

# ---------- LaTeX Resume Generator ----------
def generate_latex_resume(data):
    projects_latex = ""
    for p in data["projects"]:
        projects_latex += (
            f"\\textbf{{{p['title']}}} -- {p['tech']} \\hfill {p['year']} \\\\\n"
            "\\begin{itemize}[leftmargin=*]\n"
            f"    \\item {p['desc']}\n"
            f"    \\item {p['contrib']}\n"
            "\\end{itemize}\n\n"
        )

    certs_latex = "".join([f"    \\item {c}\n" for c in data["certifications"]]) or "    \\item None\n"
    soft_skills_latex = "".join([f"    \\item {s.strip()}\n" for s in data["soft_skills"].split(",") if s.strip()]) or "    \\item None\n"

    latex = f"""
\\documentclass[a4paper,11pt]{{article}}
\\usepackage{{latexsym}}
\\usepackage[empty]{{fullpage}}
\\usepackage{{titlesec}}
\\usepackage{{marvosym}}
\\usepackage{{fontawesome5}}
\\usepackage[utf8]{{inputenc}}
\\usepackage[hidelinks]{{hyperref}}
\\usepackage{{enumitem}}
\\usepackage{{tabularx}}

% ---------- Formatting ----------
\\pagestyle{{empty}}
\\titleformat{{\\section}}{{\\scshape\\large}}{{}}{{0em}}{{}}
\\titlespacing{{\\section}}{{0pt}}{{6pt}}{{6pt}}
\\newcommand{{\\sectionline}}{{\\vspace{{0.5\\baselineskip}}\\noindent\\makebox[\\linewidth]{{\\rule{{\\textwidth}}{{0.4pt}}}}\\vspace{{0.5\\baselineskip}}}}

\\begin{{document}}

% ---------- Header ----------
\\begin{{center}}
    {{\\Huge {data['name']}}} \\\\ \\vspace{{6pt}}
    \\faEnvelope~\\href{{mailto:{data['email']}}}{{{data['email']}}} $|$
    \\faPhone~{data['phone']} $|$
    \\faLinkedin~\\href{{{data['linkedin']}}}{{linkedin.com/in/{data['linkedin'].split('/')[-1]}}} $|$
    \\faGithub~\\href{{{data['github']}}}{{github.com/{data['github'].split('/')[-1]}}}
\\end{{center}}

\\section*{{Professional Summary}}
{data['summary']}
\sectionline

\\section*{{Education}}
{data['education']}
\sectionline

\\section*{{Technical Skills}}
\\begin{{itemize}}[leftmargin=*]
    \\item \\textbf{{Programming Languages:}} {data['skills_prog']}
    \\item \\textbf{{Libraries/Frameworks:}} {data['skills_lib']}
    \\item \\textbf{{Tools:}} {data['skills_tools']}
    \\item \\textbf{{Concepts:}} {data['skills_concepts']}
\\end{{itemize}}
\\sectionline

\\section*{{Projects}}
{projects_latex}
\\sectionline

\\section*{{Certifications}}
\\begin{{itemize}}[leftmargin=*]
{certs_latex}
\\end{{itemize}}
\\sectionline

\\section*{{Soft Skills}}
\\begin{{itemize}}[leftmargin=*]
{soft_skills_latex}
\\end{{itemize}}

\\end{{document}}
"""
    tex_path = os.path.join(tempfile.gettempdir(), f"resume_{uuid.uuid4().hex}.tex")
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(latex)
    print(f"[OK] LaTeX resume generated: {tex_path}")
    return tex_path


# ---------- Compile PDF ----------
def latex_to_pdf(tex_path):
    pdf_path = tex_path.replace(".tex", ".pdf")
    try:
        subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-output-directory", tempfile.gettempdir(), tex_path],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        print(f"[OK] PDF generated: {pdf_path}")
        return pdf_path
    except Exception as e:
        print(f"[Error: PDF generation] {e}")
        return None

# ---------- Main ----------
def main():
    api_key = get_env_var("GEMINI_API_KEY")
    if not api_key:
        print("[ERROR] Gemini API key not found in .env file.")
        sys.exit(1)

    data = get_user_input()

    # Enhance summary
    if data["summary"].strip():
        prompt = f"Improve this professional summary for a resume:\n\n{data['summary']}"
        data["summary"] = enhance_with_gemini(api_key, data["summary"], prompt)

    tex_path = generate_latex_resume(data)
    latex_to_pdf(tex_path)

if __name__ == "__main__":
    main()
