# Deployment · PowerShell

## Local

Use the README instructions. The local server listens on loopback unless PORT is provided. The image runs as UID 10001, copies the application, documents and SQLite database and binds to Cloud Run's PORT. Static files are restricted to the UI directory. No API key or persistent disk is needed. Keep the synthetic kit only.

## Public repository

The participant must sign in through the GitHub browser flow. Run these commands only after approval. For a new repository with no remote, use

```powershell
gh auth login --hostname github.com --git-protocol https --web
gh auth status
git status --short
git remote -v
gh repo create fde-academy-hackathon-ragnarok --public --source=. --remote=origin --push
gh repo view --json url,visibility
```

If origin already points to the submission repository, use `git push -u origin main`. Verify the link in a private window and submit it through the official WhatsApp form before midnight IST.

## Cloud Run

Proceed only with an approved project and confirmed free credits or free-tier coverage. Check the [Cloud Run pricing page](https://cloud.google.com/run/pricing), [source deployment prerequisites](https://cloud.google.com/run/docs/deploying-source-code) and [CLI reference](https://cloud.google.com/sdk/gcloud/reference/run/deploy). Source builds use Cloud Build and Artifact Registry. Check their usage and storage too. A one-instance cap limits scaling, but cannot guarantee a zero bill. Stop if coverage is unclear or if the console requests a billing or API change without approval.

```powershell
gcloud.cmd auth login
$project = Read-Host 'Approved Google Cloud project ID'
$service = 'fde-academy-hackathon-ragnarok'
$region = 'asia-south1'
gcloud.cmd services list --enabled --project $project
gcloud.cmd meta list-files-for-upload
gcloud.cmd run deploy $service --source . --project $project --region $region --allow-unauthenticated --cpu 1 --memory 1Gi --min-instances 0 --max-instances 1 --concurrency 8 --timeout 60s --port 8080
if ($LASTEXITCODE -ne 0) { throw 'Deployment failed' }
$url = gcloud.cmd run services describe $service --project $project --region $region --format='value(status.url)'
if ($url -notmatch '^https://') { throw 'Missing live URL' }
foreach ($p in @('/','/docs','/health')) { (Invoke-WebRequest -UseBasicParsing "$url$p").StatusCode }
$payload = @{question='How soon must I report a loss?';user=@{role='claims_executive';id='ST-003'}} | ConvertTo-Json
Invoke-RestMethod "$url/ask" -Method Post -ContentType 'application/json' -Body $payload
.\.venv\Scripts\python.exe verify.py $url
Get-Content SCORECARD.md -TotalCount 3
```

Use the HTTPS service URL for the assistant, append /docs for the API, and link the resulting live scorecard from README. Test anonymously, push the updated submission and keep it reachable through 11 AM IST on 19 December. In-process context can disappear on a cold start. Repeat the claim ID after a restart.

If a Docker engine is running, an optional local check is `docker build -t lanesure-local .` then `docker run --rm -e PORT=8080 -p 127.0.0.1:8080:8080 lanesure-local`. The source deployment itself uses the cloud build service.
