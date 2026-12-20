import pyttsx3
import speech_recognition as sr

def speak(text):
    print("🔊 Système :", text)
    try:
        engine = pyttsx3.init("sapi5")
        engine.setProperty("rate", 150)
        engine.say(text)
        engine.runAndWait()
        engine.stop()
    except Exception as e:
        print("Erreur audio :", e)

def listen():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("🎙️ Parle maintenant...")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
            texte = recognizer.recognize_google(audio, language="en-US")
            print("🗣️ Tu as dit :", texte)
            return texte.lower()
        except Exception:
            return ""

