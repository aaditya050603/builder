from flask import Flask, render_template, request, send_file, redirect, url_for, flash
import os
from dotenv import load_dotenv
import requests
import subprocess
import tempfile
import uuid

# ---------- Load environment variables ----------
def get_env_var(key):
    load_dotenv()
    return os.getenv(key)

# ---------- Enhance text using Gemini ----------
def enhance_with_gemini(api_key, section, prompt):
    url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash-latest:generateContent?key={api_key}"
    headers = {"Content-Type": "application/json"}
    data = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    try:
        response = requests.post(url, json=data, headers=headers, timeout=20)
        response.raise_for_status()
        result = response.json()
        return result["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print(f"[Error: Gemini API] {e}")
        return section

# ---------- Generate LaTeX Resume ----------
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

# ---------- Convert LaTeX to PDF ----------
def latex_to_pdf(latex_path):
    pdf_path = latex_path.replace(".tex", ".pdf")
    try:
        subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-output-directory", tempfile.gettempdir(), latex_path],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return pdf_path
    except Exception as e:
        print(f"[Error: PDF generation] {e}")
        return None

# ---------- Flask App ----------
app = Flask(__name__)
app.secret_key = "supersecretkey"

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        try:
            data = {
                "name": request.form["name"],
                "email": request.form["email"],
                "phone": request.form["phone"],
                "linkedin": request.form["linkedin"],
                "github": request.form["github"],
                "education": request.form["education"],
                "skills_prog": request.form["skills_prog"],
                "skills_lib": request.form["skills_lib"],
                "skills_tools": request.form["skills_tools"],
                "skills_concepts": request.form["skills_concepts"],
                "soft_skills": request.form["soft_skills"],
                "summary": request.form["summary"],
                "projects": [],
                "certifications": []
            }

            # Collect Projects
            num_projects = int(request.form.get("num_projects", 0))
            for i in range(num_projects):
                data["projects"].append({
                    "title": request.form.get(f"project_title_{i}", ""),
                    "tech": request.form.get(f"project_tech_{i}", ""),
                    "year": request.form.get(f"project_year_{i}", ""),
                    "desc": request.form.get(f"project_desc_{i}", ""),
                    "contrib": request.form.get(f"project_contrib_{i}", "")
                })

            # Collect Certifications
            num_certs = int(request.form.get("num_certs", 0))
            for i in range(num_certs):
                cert = request.form.get(f"cert_{i}", "")
                if cert:
                    data["certifications"].append(cert)

            # Enhance summary with Gemini
            api_key = get_env_var("GEMINI_API_KEY")
            if api_key and data["summary"].strip():
                prompt = f"Improve this professional summary for a resume:\n\n{data['summary']}"
                data["summary"] = enhance_with_gemini(api_key, data["summary"], prompt)

            # Generate resume
            latex_path = generate_latex_resume(data)
            pdf_path = latex_to_pdf(latex_path)

            if pdf_path and os.path.exists(pdf_path):
                return send_file(pdf_path, as_attachment=True, download_name="resume.pdf")
            else:
                flash("PDF generation failed. Please try again.")
                return redirect(url_for("index"))

        except Exception as e:
            flash(f"Unexpected error: {e}")
            return redirect(url_for("index"))

    return render_template("form.html")

if __name__ == "__main__":
    app.run(debug=True)
