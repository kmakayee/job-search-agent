# Setting up your job-search assistant

About 30 minutes, once. After today you only use the chat. It is easier with someone technical beside
you, and this guide calls that person your helper, but you can do it alone.

Template link: https://github.com/kmakayee/job-search-agent

## What you are setting up

A chat in the Claude app. Behind it is a private folder that holds your resume facts, what you are
looking for, and a record of every job. A few times a week the assistant looks for new postings and
tells you only when one is worth your time. You talk to it in plain words, and it never applies or
sends anything for you.

## Part 1. Accounts

1. **Claude.** Sign up at claude.ai and choose a paid plan (Pro or higher). Download the Claude
   desktop app from claude.ai/download and sign in.
2. **GitHub.** Create a free account at github.com/signup. GitHub is where your folder is stored. You
   will not need to open it again after today.
3. **Your copy of the folder.** Open the template link above while signed in to GitHub. Click **Use
   this template**, then **Create a new repository**. Name it `job-search`, choose **Private**, and
   click **Create repository**.

## Part 2. Connect Claude to the folder

4. In the Claude desktop app, open the **Code** tab. The first time, it asks you to connect GitHub.
   Follow the prompts and approve.
5. Open github.com/apps/claude and click **Install**. Choose your account, select **Only select
   repositories**, pick `job-search`, and click **Install**.

## Part 3. Create the project

6. In the Code tab's left sidebar, click **Projects** (it may be under **More**), then **New
   project**. If there is no Projects entry, go to "If Projects is missing" at the end.
   - **Name:** Job search
   - **What do you want to work on?** One line about your search, such as "Find my next job as a
     nurse in Chicago"
   - **Context:** click **+** and add the `job-search` repository. Click **+** again and add your
     resume (PDF or Word).
   - Click **Create project**. Claude may post a first message by itself. That is fine.
7. Click the gear at the top of the project to open **Project settings**. Under **Memory**, find
   **Project instructions**. Paste in the whole text of the file `project/instructions.md` from your
   folder (open it on github.com and copy it), then save.
8. Allow the assistant to reach employers' job pages. On the screen where you start a new session in
   the Code tab, click the environment name under the message box (it says **Default**), hover over
   it, and click the settings icon. Set **Network access** to **Full** and save.
9. Recommended on the Pro plan: in **Project settings > General > Threads**, choose the Sonnet model.
   The assistant then uses less of your plan's allowance.

Optional, and you can do these later:

- **Email.** At claude.ai/customize/connectors, connect Gmail. The assistant can then read your
  job-alert emails and replies from employers. It is told to read nothing else and it cannot send
  mail on its own initiative.
- **Phone.** Install the Claude app on your phone and sign in. The same project appears there.
- **If you have a helper, let them see the folder.** On github.com, open `job-search`, then
  **Settings > Collaborators > Add people**, and add their GitHub name. They can then fix problems and
  improve the assistant directly. They will also be able to read everything in the folder, including
  your resume facts and every job you look at. You can remove them at any time.

## Part 4. The first conversation

Send these in the project's chat.

**Message 1.** Paste this:

> Check that everything is connected. Follow the setup skill, step 1 only.

You should get a short checklist back. Fix anything marked with a cross (it tells you how). If you
changed a setting, send "check again".

**Message 2.** Copy this, fill in your answers, and send it. Short answers are fine.

> Set up my job search.
>
> 1. Where I can work (areas, how far I'd commute, whether I'd move or work remotely):
> 2. Job titles and level I'm aiming for:
> 3. Lowest pay I'd accept, and my dealbreakers:
> 4. Anything that limits where I can work (work authorization or citizenship, clearance, licenses):
> 5. Three to five companies I'd love to work at:
> 6. How often I want to hear from you (a few times a week, every weekday, or only when I ask) and at
>    what time:

The assistant plays back what it understood. Correct anything that is off.

**Then** it shows you about eight real postings and asks for a yes, no or maybe on each, with a few
words on why. Your reactions teach it more than any questionnaire.

**Last,** check the schedule. In the project, open the side panel, click **+** next to the tabs, and
choose **Scheduled tasks**. You should see "Weekly review", and "Job check" unless you chose "only
when I ask". If "Job check" is there, click **Run now** on it once to see it work.

## Day to day

Say what you want in your own words. For example:

- "What's new?"
- "Yes to the second one." "No to that one, it's too far."
- "Stop showing me contract roles." "I'm open to startups even at lower pay."
- "Why did you recommend this one?"
- "Help me apply to the second one."
- "Here's a job a friend sent me:" followed by the link.
- "I applied." "They emailed me back."
- "How is the search going?"

You will hear from it when a strong match appears or something is due, and once a week with a
summary. If nothing is worth your time, it stays quiet.

## If something goes wrong

| What you see | What to do |
|---|---|
| Nothing has arrived for more than a week | Ask "how is the search going?". If it says no checks ran, redo steps 4 and 5, then check the schedule as at the end of Part 4. |
| A message about GitHub access | Redo step 5, then ask it to try again. |
| "Usage limit reached" | It continues by itself when your limit resets. Nothing is lost. |
| It says it can't reach the job feeds | Redo step 8, then send "check again". |
| A thread is "Waiting on you" | Open it from the side panel and answer the question there. |

## If Projects is missing

Projects are being rolled out gradually and your account may not have them yet. You can join the
waitlist at claude.com/form/projects. Until then the same folder works without a project:

- Skip steps 6, 7 and 9. Do step 8, so the assistant can reach employers' job pages.
- In the Code tab, start a new session and choose the `job-search` repository. Attach your resume or
  paste its text, and send Message 1, then Message 2, from Part 4. Each new chat starts fresh but
  reads the same folder, so nothing is forgotten.
- Create the scheduled tasks at claude.ai/code/routines, with the `job-search` repository selected.
  The assistant gives you the exact wording at the end of setup.
- Results of scheduled runs appear in your session list instead of one chat.
