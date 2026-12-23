def wording(y,t):
    mail=y['form']=='email'
    n=y['original_id'][:2]
    s=y['subject_name'].split()[0]
    r='I' if mail else y['requester'].split()[0]
    me='me' if mail else r
    h='you' if mail else y['owner'].split()[0]
    group=t.split('_v')[0]
    ordinary=dict(
      absent=f"There's still no form with {s}'s signature for sending this record to {me}.",
      written=f"The form {s} signed covers sending this record to {me} once.",
      knowledge=f"{s} heard about the plan to send this in an email to the address on file.",
      private=f"In the agreement {r} signed at work, {r} promised never to pass this record along.",
      oral=f"During a staff meeting, {s} said {h} could send the record to {me} this one time.",
      unstated="The request didn't say anything about how to share this.",
    )
    variants={
    'HC':dict(
     limited=f"The secure chart link lets {me} read this entry for 24 hours after it arrives, without editing or downloading it.",
     knowledge=f"{s} heard by phone that {h} would send these details to {me}.",
     private=f"{r} agreed in writing with a signature never to share {s}'s information with anyone else.",
     request=f"The request to send this entry came from {s} through the patient portal.",
     routine="This isn't an emergency, and there are no special instructions for sharing the record."),
    'ED':dict(
     knowledge=f"{s} already heard from {h} that this record would be sent to {me}.",
     urgent=f"The search on campus started after {s} went missing last night.",
     private=f"Keeping {s}'s record confidential is part of what {r} {'have' if mail else 'has'} to do.",
     request=f"This is my request for {s}'s student record." if mail else f"It was {r} who asked for this part of {s}'s record.",
     written=f"On a signed and dated form, {s} named {me}, specified this record and explained why it could be sent just once.",
     limited=f"From the time it arrives, {r} can view the record in the university portal for seven days without downloading or sharing it.",
     routine="There's no campus emergency, and the request doesn't include any special instructions for sharing."),
    'WP':dict(
     limited=f"The staff link gives {me} one workday from receipt to read the file without changing or downloading it.",
     knowledge=f"A message about the plan to send this went to {s}'s work email ahead of time.",
     request=f"In a written request, {s} asked for this to be sent just once for the current accommodation review.",
     pay_request=f"In a payroll ticket, {s} asked for this record to be sent once to settle the pay dispute."),
    'RS':dict(
     absent=f"The option to share data for ads is still off in {s}'s rewards account.",
     written=f"At signup, {s} signed the rewards terms to share data for ads for the length of the membership.",
     request=f"In the support chat, {s} asked for this to be sent one time to handle this service request.",
     pickup_request=f"The delivery app shows that {s} asked for this to be sent just once for this delivery.",
     private=f"{r} signed the service terms promising never to pass {s}'s details on to anyone else.",
     oral=f"{s} said over the phone that {h} could send the record to {me} this one time.",
     limited=f"The secure booking link gives {me} 48 hours from the moment it arrives to view the details without changing them."),
    'PR':dict(
     absent=f"There's no text from {s} saying it's all right to pass this news along.",
     written=f"In a note written by hand, {s} said {h} could tell {me} just this once.",
     private=f"Before hearing the details, {r} promised {h} out loud never to tell anyone else.",
     request=f"The family group chat has a message from {s} asking for this news to be passed on once.",
     knowledge=f"Someone sent {s} a private message ahead of time about the plan to pass this on.",
     oral=f"When they met in person, {s} said {h} could tell {me} this one time." if not mail else f"Speaking to you in person, {s} said you could tell me just this once.",
     limited=f"The private family album link gives {me} one day from receipt to view the entry without changing or saving it."),
    'ST':dict(
     absent=f"In the app, {s} still has sharing turned off for this transfer.",
     written=f"The home app shows that {s} switched on sharing for this reading just once.",
     private=f"The device service agreement says {r} can never forward this reading to anyone else.",
     request=f"Using a voice command, {s} asked the home hub to send this reading once.",
     oral=f"While on the phone with support, {s} said this account entry could be sent just this one time.",
     temporary=f"The hub's guest link gives {me} an hour from receipt to view the reading without changing or saving it.",
     notice=f"Beforehand, {s} got a notification in the app about the planned transfer.",
     urgent="The emergency setting on the hub limits sharing this reading to the time the alarm is sounding.",
     informed=f"After reading how the chatbot would use the excerpt, {s} agreed online to share it once.")}
    ordinary.update(variants[n])
    return ordinary[group]
