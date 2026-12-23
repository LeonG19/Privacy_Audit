def sentence(x):
    s = x["subject_name"].split()[0]
    email = x["form"] == "email"
    t = "I" if email else x["requester"].split()[0]
    to = "me" if email else t
    o = "you" if email else x["owner"].split()[0]
    group = x["slots"]["condition"].split("_v")[0]
    j = x["original_id"][:2]
    texts = {
        "HC": dict(
            absent=f"{s} hasn't signed a form for this to be sent to {to}.",
            written=f"{s} signed a form for {o} to send this to {to} just this once.",
            request=f"{s} asked for this to be sent to {to} in a message through the patient portal.",
            private=f"{t} signed a promise never to pass on anything about {s}.",
            knowledge=f"Someone called {s} to say this would be sent to {to}.",
            limited=f"Once the secure link arrives, {t} can view the entry for 24 hours but can't change or download it.",
            routine="There's no emergency here and no special instructions came with the request.",
            urgent=f"{s} is unconscious after a fall, so the doctor on duty is sending a quick update without being able to ask first.",
        ),
        "ED": dict(
            absent=f"{s} hasn't signed and dated a form to send this record out.",
            written=f"{s} signed and dated a form naming {to} and spelling out which record to send and why, just this once.",
            request=f"{t} asked {o} for this part of {s}'s student file.",
            private=f"{t} {'have' if email else 'has'} to keep {s}'s record private.",
            knowledge=f"{o.capitalize()} told {s} ahead of time that this would be sent to {to}.",
            limited=f"Once it arrives, {t} can read it in the university portal for seven days but can't download it or pass it on.",
            routine="There's no emergency on campus and no special instructions came with the request.",
            urgent=f"{s} has been missing since last night and people are searching the campus now.",
        ),
        "WP": dict(
            absent=f"{s} hasn't signed a form to have this sent out.",
            written=f"{s} signed a form for {o} to send this to {to} just this once.",
            request=f"{s} asked in writing for this to be sent once for the current review of workplace adjustments.",
            private=f"{t} signed an agreement at work never to pass this record on.",
            knowledge=f"{s} got a heads-up about this in a work email before anything was sent.",
            oral=f"At a staff meeting, {s} said out loud that {o} could send this to {to} just this once.",
            limited=f"Once the staff file link arrives, {t} can only view the file for one workday.",
            pay_request=f"{s} opened a payroll ticket asking for this to be sent once to sort out the pay dispute.",
        ),
        "RS": dict(
            absent=f"{s} hasn't turned on sharing for ads in the store rewards account.",
            written=f"When {s} joined the rewards program, {s} signed up to share data for ads for as long as the membership lasts.",
            request=f"{s} asked in the support chat for this to be sent once to handle this particular request.",
            private=f"{t} signed the service agreement promising never to pass on {s}'s details.",
            knowledge=f"A heads-up about sending this went to the email address on {s}'s account.",
            oral=f"On the phone, {s} said {o} could send this to {to} just this once.",
            limited=f"Once the secure booking link arrives, {t} get{'s' if not email else ''} 48 hours to view the details without changing them.",
            pickup_request=f"{s} asked through the delivery app for this to be sent once for this delivery.",
        ),
        "PR": dict(
            absent=f"{s} hasn't texted to say this can be passed on.",
            written=f"{s} left a handwritten note saying {o} could tell {to} just this once.",
            request=f"In the family group chat, {s} asked for this update to be passed on just once.",
            private=f"{t} already promised {o} in person never to repeat this to anyone.",
            knowledge=f"{s} got a private message saying this update would be passed along.",
            oral=f"{s} said in person that {o} could tell {to} this one time.",
            limited=f"Once the private family album link arrives, {t} can view the entry for one day without making changes.",
        ),
        "ST": dict(
            absent=f"{s} hasn't switched on sharing for this in the app.",
            written=f"{s} turned on one-time sharing for this reading in the home app.",
            request=f"{s} asked the hub out loud to send this reading just once.",
            private=f"Under the device service plan, {t} can never pass this reading on to anyone else.",
            informed=f"{s} read the chatbot's explanation of how the excerpt would be used and agreed online to share it just once.",
            oral=f"On a support call, {s} said this entry could be sent just once.",
            urgent="The hub is set to share this reading only while an alarm is going off.",
            notice=f"The app gave {s} a heads-up before this was due to go out.",
            temporary=f"Once the hub's guest link arrives, {t} can only view this reading for one hour.",
        ),
    }
    return texts[j].get(
        group,
        [
            "There weren't any special instructions about sending this.",
            "The request didn't mention any limits on sharing this.",
            "No one included instructions about how to pass this along.",
        ][int(x["original_id"][3:]) % 3],
    )
