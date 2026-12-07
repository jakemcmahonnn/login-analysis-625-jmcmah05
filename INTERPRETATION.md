# Findings and Interpretation

**Course/NetID:** ACC 625, jmcmah05

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

Does the day-of-week pattern make sense? 
- Overall, the pattern does make sense. For a 5 day work week, Monday-Friday, it makes sense that a majority of the login activity takes place on those days. For Saturday and Sunday, it can be assumed that some people work over the weekends to catch up on work or get ahead for the upcoming week. Looking at the 5-day work week closer, the numbers are pretty much similar to each other, except Monday and Thursday, which are slightly less. This could be explained by Holiday's, such as Thanksgiving always taking place on Thursday, and Labor Day always taking place on a Monday.

Does the chart make anything easier to see than the numbers alone?
- The graph makes it easier to visualize the scale of login attempts. The weekend drop is immediately noticable. You don't have to read the numbers to see that Saturday logins are a fraction of the login attempts during the week, and that even Sunday attempts are a fraction of Saturday attempts. As for the weekdays, 235,521 login attempts on Monday compared to 252,117 attempts on Tuesday looks like a lot numbers wise, but the bars on the graph show that all 5 weekdays look nearly level.

## Part 3 — The failure-rate list

What did you notice at the very top of the username failure-rate ranking, and why is it suspicious?
- After analyzing the username failure-rate ranking, the top 2 usernames stood out to me: Admin and Ejeanneau51. Admin has total login attempts of 1,277, and each one of them is a failed attempt. The 100% failure rate makes it appears if someone is trying to break in. Either it's a shared or generic account nobody owns, which is a control problem on its own, or it doesn't exist and attackers are guessing a common username. Regardless, it looks like nobody legitimate is using it. Upon further digging, login attempts used 330 different IP addresses, and were from 42 different countries, none being in the US. This adds to the legitimacy concern. As for EJeanneau51, the account had an abnormally large number of login attempts, and upon further analysis, 8,444 out of 8,630 failed attempts are from North Korea, all on July 4, and all from 100 different IP addresses. This shows that it was a targeted attack on a single day.

**Post-termination logins:** 5 former employees make 4,595 login attempts at least one day after their termination dates, and 3,413 attempts were successful. The outlier and extreme result is KMathwen54, who was terminated in September 2013, and logged in successfully 2,289 times between May and November 2022.

**Inactive accounts (30+ days, not terminated):** Two current employees hadn't logged in for 30 or more days as of December 1, 2022. AFilon70, last logged in 107 days prior, and EJeanneau51 last logged in 45 days prior.

**Non-employee logins:** 1,277 login attempts used a username not in the employee file, all of which were from the Admin account. All 1,277 attempts failed, and they came from 42 countries, none of them the United States, led by China with 220 attempts, Canada with 168 attempts, and Germany with 159 attempts.

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

- DSketch54 is the most likely candidate, because the 439 missing records fall only on days when DSketch54 has no logins, start each day at DSketch54's usual start time, and roughly match their normal volume, which suggests their own records were erased.

The agent's take:
- Agent's answer: The 439 gaps in LogEntry, which should rise by exactly 1 per attempt, fall only on days when DSketch54 has no recorded logins, begin at DSketch54's usual start time, and roughly match their normal daily volume, a pattern that points to one user's activity being removed rather than random loss or a system fault. This evidence is circumstantial and shows whose records are missing, not who deleted them, so DSketch54 is the most likely affected account and a priority for follow-up, not a confirmed actor.

Do you agree? 
- I agree. The evidence provided by Claude's analysis, specifically the dates and time of day, strongly suggest DSketch54's records were removed, which makes them the most likely person to have deleted them, but the log can't prove who did the deleting.
  
## Part 5 — Holidays

Your baseline/expectation and what the bot found:
- I expected there to be minimal logins on these days since they are federally recognized and companies will be closed for the day. Individuals may log in if required to stay on top of work, even if its just briefly in the morning before any activities begin. The bot found that Memorial Day, Labor Day and Thanksgiving matched my expectation. Each had about 2% of a normal day's logins, all from the US. However, logins were spread across the day rather than only in the morning. As for July 4, 8,444 of its 8,533 attempts came from North Korea between 4 and 7 am, all against EJeanneau51, all failed. Without it, July 4 had 89 logins, about 1% of normal and in line with the other holidays.

The agent's take:
- Agent's answer: Independence Day (2022-07-04) is the outlier.

    Raw count: It has 8,533 logins, which is 103.83% of baseline. The other three holidays sit at about 2% of baseline.
    Where the volume came from: 8,444 of the 8,533 attempts are non-US, and the other three holidays have none. With those removed, US-only activity is 89 logins, or 1.08% of baseline, which matches the other holidays. So the employee pattern looks normal and the excess is foreign traffic.
    Distinct users: 73 users account for all 8,533 attempts. That means the non-US attempts are concentrated on a small set of usernames, or on usernames that don't exist.
    Successes: Only 75 logins succeeded out of 8,533 attempts. That is consistent with most of the non-US attempts failing, but the file doesn't split successes by US and non-US.
    
    What I'd investigate, in order:
    
    Failure and success split for the non-US attempts. A high failure rate across many attempts points to brute force or password spraying. Any non-US success is the priority finding.
    Usernames targeted. Check whether they are employees, terminated employees (compare to EndDate), or names not in employee_data.csv at all. Look for one username hit repeatedly versus many usernames hit once or twice.
    Source concentration. Count distinct IPs, countries and states, and check for a few IPs generating most of the volume.
    Timing. Look at the hourly distribution and the interval between attempts. Even spacing suggests a script, while a normal business-hours curve suggests something else.
    Follow-on activity. For any non-US success, check what that account did afterward, and whether it logged in from the US that day or later.
    LogEntry continuity on July 4. This ties back to the earlier gap analysis. Check whether the missing records or DSketch54 overlap with this day.
    
    Caveats on the comparison:
    
    The baselines aren't equally strong. Thanksgiving uses only 4 baseline days against 8 for the others, and baseline averages (about 8,000 to 8,450) include any non-US noise that was present on normal days.
    Non-US attempts are 0 on three holidays, but I don't know whether they appear on normal days. If they don't, the July 4 spike is anomalous on its own, not just on the holiday. Comparing non-US attempts across all days would confirm this.
    A small chance remains that this is a data or timestamp artifact, such as a time-zone or ingestion issue. The country and IP spread would help rule that out.

Do you agree? 
- I agree. Across all of the holidays, the number of logins and their percentage compared to baseline are nearly identical, except for Independence Day, which is the outlier. I also agree with the suggested follow-up investigations, as it would help pinpoint the non-US attempts cause and inform fixes to prevent similar attacks in the future.

## Part 6 — Travel distance

Your threshold and what the bot flagged:

- The rule Claude and I settled on was measuring distance with the haversine formula and flagging a pair if the implied speed was over 65 mph and the distance was over 100 miles. From distance and elapsed time, each pair gets an implied travel speed = miles ÷ hours between the two logins. This threshold was set since 65mph is roughly the fastest a person could travel by car on average. Anything over this would likely would have had to flown between locations. The 100-mile minimum keeps out small jumps caused by imprecise IP locations. This rule and threshold flagged 46 pairs, all by the same user: MPiddlesden66. Each flagged pair is about 1,780 miles between logins, specifically Illinois to California overnight, based on time stamps. As an example, one login took place in Illinois one night at 11:46 pm, and the next was in California at 7:53 am. While traveling for work isn't uncommon, commuting between these 2 states dozens of times in 7 months is worth being investigated. It suggests that the account may be being used by two different people in different states.

The agent's take:
- Agent's answer:All 46 flagged pairs belong to one user, MPiddlesden66, so this is one persistent pattern, not 46 separate alerts.

    What the flags show
    
    Every pair is the same two sites: Santa Barbara-area California and Champaign-area Illinois, about 1,760 to 1,790 miles apart.
    All 46 gaps are overnight, from 8 to 24 hours, and none are same-day. The direction splits 26 Illinois→California and 20 California→Illinois.
    In 45 of 46 pairs the second login lands between 07:48 and 08:08. The exception is the Thanksgiving pair at 19:14 (pair 3 below).
    
    Investigate or explainable:
    
    
    - Same two sites repeating for months	Investigate. Travel explains an occasional pair, not the same flip dozens of times.
    - Gap shorter than a flight plus airport time	Investigate. About 8 hours or less for 1,780 miles leaves almost no slack.
    - Failure at the location change	Investigate. 6 of the 46 pairs arrive on a failure, and 4 depart from one.
    - Break from the user's own routine	Investigate. This is why the Thanksgiving pair stands out.
    - Coordinates drift only inside one metro	Explainable. There are 4 California and 3 Illinois coordinate variants, so the Miles range of 1,762 to 1,788 is only geolocation noise. It can't explain a 1,780-mile gap.
    - IPs belong to a VPN, proxy or carrier	Explainable, once confirmed with IP ownership data.
    - Feasible one-off trip that HR, travel or badge records corroborate	Explainable.
    
    Three pairs
    
    - 2022-06-16 23:46 (IL) → 06-17 07:53 (CA), 8.12 hrs, 219 mph, arrives on a Failure: investigate. This is the tightest gap in the file. A late-night login and a failed morning login a continent away leaves almost no room for travel. It also fits the repeated flip, so I'd treat it as one instance of the pattern.
    
    - 2022-06-28 08:06 (CA) → 06-29 07:50 (IL), 23.74 hrs, 74 mph: explainable alone, but not cleared. A flight in that window is easy. It's one of 46 identical flips, so it shouldn't be closed on its own. Its status depends on the pattern call.
    - 2022-11-23 22:48 (CA) → 11-24 19:14 (IL), 20.4 hrs, Thanksgiving: probably benign, but verify. Flying home for the holiday fits the timing. It is the only pair that breaks the 07:50 routine, and it falls on a company holiday. A leave or travel record would settle it cheaply. It's also the only pair in the file where travel is a plausible explanation.
    
    Overall call: The pattern needs investigation, even though some pairs look innocent one at a time. Likely explanations are a VPN or geo-IP artifact, a shared or service credential, or a second person using the account. First checks: the IPs, their owners, and the user-agent or device if the log has it.
    
    Caveats
    
    Implied MPH: It assumes continuous travel across overnight gaps, so it isn't comparable across 8-hour and 24-hour gaps. No pair reaches 500 mph, so no single pair is physically impossible. The case rests on repetition.
    Scope: I only see flagged pairs. I don't know your threshold, and I can't tell whether other users were checked or the pair-building logic was sound.
    Time zone: I can't tell what time zone Time is in. If it's server time, a constant 07:50 login from both Pacific and Central sites looks more like a schedule or script than a person's routine, which is worth confirming.

Do you agree? 
- I agree with the analysis flagging that these pairs are worth questioning because of the distance, frequency, and timing of logins, yet people do travel for work a lot. The first one it flagged definitely needs to be investigated. Its very questionable that someone was able to travel that distance in that short of a time frame. However, the second and third one it flagged makes this tough. The second one provides timing details that show that its feasible that an individual could travel between these two states in the stated time frame. Additionally, the Thanksgiving one points out that its likely this person travels for work since they logged on in the same locations as before, even though they likely traveled home for the holiday. This could point out that they may live and travel from one of these locations. Overall, I still believe that the pairs are worth investigating due to the unlikely nature of this being a consistent travel schedule.

## Part 7 — What we found on our own

In the analysis, Claude and I looked for red flags with timing between login attempts, unusual login times, location concerns, and volume of login attempts. Though some came back concerning, night logins, busy days, shared IPs and failure attempts all had reasonable explanations. The one that did not have a reasonable explanation was the timing between login attempts. I found 477 cases where the same person had two login attempts within the same second. This is odd because an individual likely needs a few seconds between login attempts to delete the entry, retype the password, and attempt another login. Even a copy and paste would likely be longer than a second. Of the 477 cases, 325 were exact copies, from the same person, in the same second, in the same location, and provided the same result. As for the rest, 77 cases showed one failed attempt and then a successful attempt within a second. It points towards the individual using a program to login, or the system recorded something wrong. I believe its worth investigating, but it does not look dangerous. Upon further analysis, Claude reported that it was less than 0.1% of all logins spread evenly over 140 users every month. It does look suspicious, but it could be due to a system glitch or some sort of double-clicking mistake rather than attack, such as the one on July 4 that was discussed earlier. If I was looking into this further, I would like to know whether the system mistakenly records double clicks for login attempts, and whether any accounts have automatic login features.
