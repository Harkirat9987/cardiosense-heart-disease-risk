# Hosting CardioSense with GitHub and Streamlit Community Cloud

GitHub Pages cannot run this app because CardioSense is a Python Streamlit application, not a static HTML site. Use GitHub as the source repository and Streamlit Community Cloud as the hosting service.

## 1. Push to GitHub

Create a new GitHub repository named `cardiosense-heart-disease-risk` and push this project:

```powershell
git remote add origin https://github.com/YOUR-USERNAME/cardiosense-heart-disease-risk.git
git branch -M main
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username.

## 2. Deploy on Streamlit Community Cloud

1. Open `https://share.streamlit.io/`.
2. Sign in with GitHub.
3. Select **New app**.
4. Choose the repository `cardiosense-heart-disease-risk`.
5. Set the branch to `main`.
6. Set the main file path to `app.py`.
7. Click **Deploy**.

The app trains the model automatically if `artifacts/models/cardiosense_model.joblib` is not present, so generated model artifacts do not need to be committed.

## 3. Configure Admin Login

The Admin page allows a CSV upload, dataset append/replace, and model retraining.

Default demo credentials:

```text
Username: admin
Password: CardioSense@2026
```

For a public deployment, set stronger credentials in Streamlit Cloud:

1. Open the deployed app settings.
2. Go to **Secrets**.
3. Add:

```toml
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "your-strong-password"
```

4. Save and reboot the app.

Uploaded data on Streamlit Cloud is runtime-local and may reset after restart or redeployment. For permanent dataset updates, commit the updated `data/heart_disease.csv` to GitHub.

## 4. Files Required by the Host

- `app.py`
- `requirements.txt`
- `src/cardiosense/`
- `data/heart_disease.csv`
- `.streamlit/config.toml`

## 5. After Deployment

Use the deployed app URL in your project viva or report appendix. Keep the report PDF separately as the official institute submission.
