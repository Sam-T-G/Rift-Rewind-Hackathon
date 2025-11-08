# Quick Start Guide - Running the App

## Frontend Development Server

The frontend is now running. To access it:

1. **Open your browser** and navigate to:
   ```
   http://localhost:3000
   ```

2. **What you'll see:**
   - Home page with recap form
   - Summoner name input
   - Region selector
   - Persona selection (Gangplank, Ahri, Thresh, Garen)
   - Friends recap option

3. **What works locally:**
   - UI rendering and navigation
   - Form validation
   - Responsive design
   - Styling and animations

4. **What won't work (requires backend):**
   - API calls will fail (expected - backend not deployed)
   - Recap generation
   - Status polling

## Server Status

The Next.js development server should be running on port 3000.

**To check if it's running:**
```bash
lsof -ti:3000
```

**To stop the server:**
```bash
pkill -f "next dev"
# Or find the PID and kill it:
# kill $(cat /tmp/nextjs-pid.txt)
```

**To restart:**
```bash
cd frontend
npm run dev
```

## Full Stack Testing

For full end-to-end testing, you need:

1. **AWS Deployment** (1-2 hours):
   ```bash
   cd infrastructure
   cdk deploy --all
   ```

2. **Riot API Key** in AWS Secrets Manager

3. **Frontend Environment Variable**:
   ```bash
   echo "NEXT_PUBLIC_API_BASE_URL=<YOUR_API_URL>" > frontend/.env
   ```

## Current Status

- Frontend: Running locally on http://localhost:3000
- Backend: Requires AWS deployment
- Infrastructure: Ready to deploy (CDK stacks defined)

---

**Next Steps**: Open http://localhost:3000 in your browser to see the UI!

