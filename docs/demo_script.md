# PhishGuard AI — Demonstration Script

**Suggested duration:** 2–3 minutes.

## 1. Introduction (0:00–0:20)

Show the application's home page.

Explain:

"PhishGuard AI is an educational application that analyzes URLs and website screenshots to estimate whether they resemble phishing or legitimate websites."

Mention that it is an academic prototype, not a replacement for professional security tools.

## 2. API overview (0:20–0:40)

Show the backend API documentation at `/docs`.

Briefly introduce the main endpoints:

- `/predict/url`
- `/predict/image`
- `/history`
- `/statistics`

Explain that the backend uses the selected URL and visual models for inference.

## 3. Screenshot analysis (0:40–1:10)

Open the image analysis interface.

1. Select a fictional demonstration screenshot.
2. Submit it for analysis.
3. Show the predicted class and confidence.
4. Explain the visual result and Grad-CAM explanation, if available.

The deployed visual model is the fine-tuned EfficientNetB0.

## 4. URL analysis (1:10–1:40)

Open the URL analysis interface.

Use a fictional example such as:

`http://paypa1-secure.example/login/verify`

Submit the URL and show the prediction, confidence and URL feature explanation.

Do not open the example URL in a browser. It is only an input string for the demonstration.

The deployed URL classifier is U3 MLP.

## 5. History and statistics (1:40–2:20)

Show the prediction history and, if available in the interface:

- Previous predictions.
- Prediction details.
- Statistics.
- CSV export.
- Feedback functionality.

Explain that predictions are stored so that users can review previous analyses.

## 6. Conclusion (2:20–2:50)

Summarize the two main analysis modes:

- URL-based detection.
- Screenshot-based detection.

Mention the main limitations: the visual classifier needs improvement, the two modalities are not paired in the current dataset, and multimodal fusion has not been experimentally validated.

Conclude:

"A prediction is an indication, not proof. PhishGuard AI is a prototype intended for educational and experimental purposes."

## Safety

- Use only fictional or authorized demonstration inputs.
- Never visit real phishing URLs.
- Never upload private credentials or sensitive personal information.
- Do not present experimental multimodal functionality as a validated detection result.
