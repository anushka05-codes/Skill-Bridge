"""
Automated verification tests for SkillBridge backend, Pandas gap engine,
SQLite persistence, authentication, and BeautifulSoup JD skill extraction.
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as skillbridge_app
from database import init_db
from scraper_utils import extract_skills_from_jd_html


class SkillBridgeTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp_db.close()
        skillbridge_app.DB_PATH = self.tmp_db.name
        init_db(self.tmp_db.name)
        skillbridge_app.app.config["TESTING"] = True
        self.client = skillbridge_app.app.test_client()

    def tearDown(self):
        if os.path.exists(self.tmp_db.name):
            os.unlink(self.tmp_db.name)

    def test_homepage_and_health(self):
        res_health = self.client.get("/api/health")
        self.assertEqual(res_health.status_code, 200)
        self.assertEqual(res_health.get_json()["status"], "ok")

        res_home = self.client.get("/")
        self.assertEqual(res_home.status_code, 200)
        html = res_home.get_data(as_text=True)
        self.assertIn("Your Skills. Your Potential.", html)
        self.assertIn("AI-POWERED CAREER INTELLIGENCE", html)

    def test_roles_seed_and_search(self):
        res = self.client.get("/api/roles")
        self.assertEqual(res.status_code, 200)
        roles = res.get_json()["roles"]
        titles = {r["title"] for r in roles}
        expected = {
            "Data Analyst",
            "Business Analyst",
            "Data Scientist",
            "Software Developer",
            "UI/UX Designer",
            "Cybersecurity Analyst",
            "AI/ML Engineer",
        }
        self.assertEqual(titles, expected)

        res_search = self.client.get("/api/roles?q=Figma")
        self.assertEqual(len(res_search.get_json()["roles"]), 1)
        self.assertEqual(res_search.get_json()["roles"][0]["title"], "UI/UX Designer")

    def test_deterministic_gap_analysis_data_analyst_amazon(self):
        payload = {
            "target_role": "Data Analyst",
            "dream_company": "Amazon",
            "skills": [
                {"name": "py", "proficiency": "Intermediate"},
                {"name": "PostgreSQL", "proficiency": "Intermediate"},
                {"name": "MS Excel", "proficiency": "Intermediate"},
                {"name": "Power BI", "proficiency": "Beginner"},
            ],
        }
        res = self.client.post("/api/analyze", json=payload)
        self.assertEqual(res.status_code, 200)
        analysis = res.get_json()["analysis"]

        # Verify normalization & deterministic scoring
        possessed_names = {s["name"] for s in analysis["possessed_skills"]}
        improve_names = {s["name"] for s in analysis["skills_to_improve"]}
        missing_tech = {s["name"] for s in analysis["missing_technical_skills"]}

        self.assertIn("Python", possessed_names)
        self.assertIn("SQL", possessed_names)
        self.assertIn("Excel", possessed_names)
        self.assertIn("Power BI", improve_names)
        self.assertIn("Advanced SQL", missing_tech)
        self.assertIn("Statistics", missing_tech)

        # Higher proficiency must yield strictly higher match score
        payload_advanced = {
            "target_role": "Data Analyst",
            "dream_company": "Amazon",
            "skills": [
                {"name": "Python", "proficiency": "Advanced"},
                {"name": "SQL", "proficiency": "Advanced"},
                {"name": "Excel", "proficiency": "Advanced"},
                {"name": "Power BI", "proficiency": "Advanced"},
                {"name": "Statistics", "proficiency": "Intermediate"},
            ],
        }
        res2 = self.client.post("/api/analyze", json=payload_advanced)
        score_1 = analysis["overall_match_score"]
        score_2 = res2.get_json()["analysis"]["overall_match_score"]
        self.assertGreater(score_2, score_1)

        # Roadmap must contain Beginner, Intermediate, Advanced keys
        self.assertTrue(set(["Beginner", "Intermediate", "Advanced"]).issubset(analysis["roadmap"].keys()))

    def test_auth_demo_login_and_roadmap_toggle(self):
        res_login = self.client.post("/api/auth/login", json={"demo": True})
        self.assertEqual(res_login.status_code, 200)
        data = res_login.get_json()
        self.assertEqual(data["user"]["email"], "demo@skillbridge.ai")
        initial_score = data["live_analysis"]["overall_match_score"]

        # Toggle Statistics milestone completed -> readiness score increases
        res_toggle = self.client.post(
            "/api/roadmap/toggle",
            json={"skill_name": "Statistics", "tier": "Intermediate", "completed": True},
        )
        self.assertEqual(res_toggle.status_code, 200)
        updated = res_toggle.get_json()
        self.assertIn("statistics", updated["completed_skills"])
        self.assertGreater(updated["live_analysis"]["overall_match_score"], initial_score)

    def test_register_and_profile_update(self):
        res_reg = self.client.post(
            "/api/auth/register",
            json={
                "name": "Priya Verma",
                "email": "priya@college.edu",
                "password": "password123",
                "target_role": "AI/ML Engineer",
                "dream_company": "Google",
            },
        )
        self.assertEqual(res_reg.status_code, 201)
        self.assertEqual(res_reg.get_json()["user"]["target_role"], "AI/ML Engineer")

        res_prof = self.client.put(
            "/api/profile",
            json={
                "name": "Priya Verma",
                "target_role": "Data Scientist",
                "dream_company": "Microsoft",
                "experience_level": "Final-Year CS Student",
                "bio": "ML & Stats enthusiast",
            },
        )
        self.assertEqual(res_prof.status_code, 200)
        self.assertEqual(res_prof.get_json()["user"]["target_role"], "Data Scientist")

    def test_beautifulsoup_jd_extraction(self):
        html = "<ul><li>Strong <b>Python</b> and PostgreSQL</li><li>Experience with Power BI &amp; Stats</li></ul>"
        extracted = extract_skills_from_jd_html(html)
        self.assertIn("Python", extracted)
        self.assertIn("SQL", extracted)
        self.assertIn("Power BI", extracted)
        self.assertIn("Statistics", extracted)

        res = self.client.post("/api/extract-jd", json={"content": html})
        self.assertEqual(res.status_code, 200)
        self.assertIn("Python", res.get_json()["extracted_skills"])

    def test_static_assets_and_dashboard_endpoint(self):
        with self.client.get("/css/styles.css") as css_res:
            self.assertEqual(css_res.status_code, 200)
            self.assertIn("#080b0a", css_res.get_data(as_text=True))

        with self.client.get("/js/config.js") as cfg_res:
            self.assertEqual(cfg_res.status_code, 200)
            self.assertIn("SKILLBRIDGE_CONFIG", cfg_res.get_data(as_text=True))

        with self.client.get("/js/app.js") as js_res:
            self.assertEqual(js_res.status_code, 200)
            self.assertIn("initHeroLightTrails", js_res.get_data(as_text=True))

        # Unauthenticated dashboard returns 401
        unauth = self.client.get("/api/dashboard")
        self.assertEqual(unauth.status_code, 401)

        # Authenticated dashboard returns full payload
        self.client.post("/api/auth/login", json={"demo": True})
        dash = self.client.get("/api/dashboard")
        self.assertEqual(dash.status_code, 200)
        payload = dash.get_json()
        self.assertIn("live_analysis", payload)
        self.assertIn("roadmap_stats", payload)
        self.assertIn("activities", payload)

    def test_cors_and_bearer_token_auth_for_vercel_render(self):
        # Simulate cross-origin request from Vercel frontend to Render API
        login_res = self.client.post(
            "/api/auth/login",
            json={"demo": True},
            headers={"Origin": "https://skillbridge-demo.vercel.app"},
        )
        self.assertEqual(login_res.status_code, 200)
        self.assertEqual(
            login_res.headers.get("Access-Control-Allow-Origin"),
            "https://skillbridge-demo.vercel.app",
        )
        token = login_res.get_json().get("token")
        self.assertTrue(token)

        # Use a brand-new client with zero cookies to prove Bearer token auth works cross-origin
        fresh_client = skillbridge_app.app.test_client()
        dash_res = fresh_client.get(
            "/api/dashboard",
            headers={
                "Origin": "https://skillbridge-demo.vercel.app",
                "Authorization": f"Bearer {token}",
            },
        )
        self.assertEqual(dash_res.status_code, 200)
        self.assertEqual(dash_res.get_json()["user"]["email"], "demo@skillbridge.ai")


if __name__ == "__main__":
    unittest.main()
