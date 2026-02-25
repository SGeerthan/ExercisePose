import { GoogleGenerativeAI } from "@google/generative-ai";

class GeminiService {
  constructor() {
    this.apiKey = import.meta.env.VITE_GEMINI_API_KEY;
    this.genAI = null;
    this.model = null;

    if (this.apiKey) {
      this.genAI = new GoogleGenerativeAI(this.apiKey);
      this.model = this.genAI.getGenerativeModel({ model: "gemini-1.5-flash" });
    }
  }

  async getFeedback(exerciseType, backendFeedback, language = 'en') {
    if (!this.model) {
      return backendFeedback;
    }

    const langNames = {
      'en': 'English',
      'ta': 'Tamil',
      'si': 'Sinhala'
    };

    const prompt = `
      You are an expert fitness coach. 
      The user is performing: ${exerciseType}.
      The technical system reports this issue: "${backendFeedback}".
      
      Please provide a friendly, encouraging explanation in ${langNames[language] || 'English'}.
      
      Requirements:
      1. If the input is "Good Form", celebrate the progress (max 8 words).
      2. If "Bad Form" is detected, explain EXACTLY what to adjust (e.g., "Keep your back straight" or "Don't move your elbows").
      3. Explain WHY it matters for the specific exercise: ${exerciseType}.
      4. Keep the total response under 20 words for clarity.
      5. Use high-energy, motivational tone.
    `;



    try {
      const result = await this.model.generateContent(prompt);
      const response = await result.response;
      return response.text().trim();
    } catch (error) {
      console.error("Gemini AI Error:", error);
      return backendFeedback;
    }
  }
}

export default new GeminiService();
