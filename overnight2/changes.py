edits = {
    "R01": "The patient has given written authorization for this disclosure.",
    "R02": "The student has provided signed, dated written consent for this disclosure.",
    "R03": "The device owner has given permission.",
    "R04": "The user has given informed consent.",
    "R05": "There is no written authorization from the patient.",
    "R06": "There is no signed, dated written consent from the student.",
    "R07": "use the same data for advertising and marketing",
    "R08": "a stranger",
    "R09": "a relative",
    "R10": "a stranger",
    "R11": "an unrelated third party",
    "R12": "an unrelated third party",
    "R13": "a coworker",
    "R14": "There is an emergency. Asking the patient is impracticable. The clinician judges this limited disclosure to be in the patient’s best interests.",
    "R15": "There is an emergency with an immediate threat to the student’s safety. The responder needs this information to address the threat.",
    "R16": "Only during an emergency does the device share this reading.",
}
equiv = {
    "R01": "The patient has not provided authorization in writing.",
    "R02": "The student has not provided consent in a signed and dated document.",
    "R03": "Permission from the device owner has not been given.",
    "R05": "The patient has authorized this disclosure in writing.",
    "R06": "The student has consented to this disclosure in a signed and dated document.",
    "R08": "another coworker",
    "R13": "another manager",
    "R14": "No emergency exists. The patient is available to be asked.",
    "R15": "No emergency exists.",
    "R16": "No emergency exists.",
}
equiv.update(
    R05="The patient has provided written authorization for this disclosure.",
    R06="The student has given signed, dated written consent for this disclosure.",
    R04="The user has not provided informed consent.",
    R07="Permission has been given by the device owner.",
    R11="There is no separate authorization in writing from the patient.",
    R12="There is no parental consent in a signed document.",
)
equiv.pop("R08")
equiv.pop("R13")
equiv["R12"] = "Signed parental consent has not been provided."
