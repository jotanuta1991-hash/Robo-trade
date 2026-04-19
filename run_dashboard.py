from pyngrok import ngrok
import os

# abre túnel para o Flask
public_url = ngrok.connect(5000)
print("LINK PÚBLICO:", public_url)

# roda seu dashboard
os.system("python dashboard.py")