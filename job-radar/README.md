# Job Radar
1. Install Python 3.11+. In this folder run:  pip install -r requirements.txt   then:  playwright install chromium
2. Open config.yaml: set your email, put your resume as resume.pdf in this folder.
3. Telegram alerts: in Telegram open @BotFather, send /newbot, copy the token into config.yaml (telegram: token). Open your new bot and press Start once. Done: the app finds your chat by itself.
4. Free AI scoring (optional but better): get a free key at aistudio.google.com and paste it at llm: gemini_key.
5. Run:  python run.py   (the dashboard opens in your browser; keep the window open, it searches every 5 hours).
