# Webhook Receiver (Flask + MongoDB)

A minimal Flask app that receives GitHub webhook events (push, pull request, merge), stores them in MongoDB, and displays the latest activity in a simple UI that refreshes every 15 seconds.

## Requirements

- Python 3.9+
- MongoDB (local or Atlas)
- Git
- Ngrok (for public webhook testing)

## Setup

1. Create and activate a virtual environment (optional)
   - Windows
     - `python -m venv venv`
     - `venv\Scripts\activate`

2. Install dependencies
   - `pip install -r requirements.txt`

3. Start MongoDB (local) or set `MONGO_URI` for Atlas.

4. Run the app
   - `python app.py`

Open the UI at `http://localhost:5000`.

## Environment variables (optional)

- `MONGO_URI` (default: `mongodb://localhost:27017/`)
- `MONGO_DB` (default: `github`)
- `MONGO_COLLECTION` (default: `events`)

## Webhook setup (action-repo)

1. Run ngrok:
   - `ngrok http 5000`
2. Copy the HTTPS URL, then add a webhook in your GitHub `action-repo`:
   - Payload URL: `https://<your-ngrok-url>/webhook`
   - Content type: `application/json`
   - Events: Push, Pull request

## Test it

1. Push a commit to `action-repo`.
2. (Optional) Open a pull request and merge it.
3. Refresh `http://localhost:5000` and you should see entries appear.

## Output format

The UI renders events in the required format:

- **Push**: `{author} pushed to {to_branch} on {timestamp}`
- **Pull Request**: `{author} submitted a pull request from {from_branch} to {to_branch} on {timestamp}`
- **Merge**: `{author} merged branch '{from_branch}' to '{to_branch}' on {timestamp}`

## Notes

- The UI polls every 15 seconds and only shows new events since the last refresh.
- Duplicate events are ignored in the UI.
