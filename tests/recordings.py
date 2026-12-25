"""Made-up CSV files in the layouts that both readers must treat alike."""

WATCH = """Name,Example Person
Date of Birth,"1 Jan 1990"
Recorded Date,2026-01-15 12:00:00 +0100
Classification,Sinus Rhythm
Symptoms,
Software Version,1.90
Device,"Watch0,1"
Sample Rate,512 hertz


Lead,Lead I
Unit,µV

"""

# name: (text, column, expected values, expected rate)
READABLE = {
    "plain": ("ecg\n0.1\n-2e-1\n0.3", "ecg", [0.1, -0.2, 0.3], None),
    "two columns": ("time,ecg\n0,0.1\n1,0.2\n", "ecg", [0.1, 0.2], None),
    "text in another column": ("label,ecg\na,1\nb,2\n3,4", "ecg", [1, 2, 4], None),
    "watch export": (WATCH + "-12.5\n0\n13.25\n", "ecg", [-12.5, 0, 13.25], 512),
    "watch export, Windows lines": ((WATCH + "-12.5\n0\n13.25\n").replace("\n", "\r\n"), "ecg", [-12.5, 0, 13.25], 512),
    "watch export, quoted decimal commas": (WATCH + '"-12,5"\n"0,25"\n13\n', "ecg", [-12.5, 0.25, 13], 512),
    "translated labels": ('Name,A\nGerät,"Watch0,1"\nAbtastrate,512 Hertz\n\nEinheit,µV\n\n1.5\n2.5', "ecg", [1.5, 2.5], 512),
    "details above a table": ("Sample Rate,360\ntime,lead_II\n0,0.1\n1,0.2", "lead_II", [0.1, 0.2], 360),
    "details without a rate": ("Name,A\nDate,2026\n\ntime,ecg\n0,0.1\n1,0.2", "ecg", [0.1, 0.2], None),
    "semicolons and commas": ("time;ecg\n0;0,12\n1;-1,3e-1\n2;4", "ecg", [0.12, -0.13, 4], None),
    "semicolons and dots": ("time;ecg\n0;0.12\n1;1.3", "ecg", [0.12, 1.3], None),
    "semicolons with details": ("Name;A\nAbtastrate;250,5 Hz\n\nzeit;ekg\n0,0;0,12\n0,1;1,3", "ekg", [0.12, 1.3], 250.5),
    "quoted semicolon in a header": ('"a;b",ecg\n1,2\n3,4', "ecg", [2, 4], None),
}

# name: (text, column)
UNREADABLE = {
    "bad value first": ("ecg\nNaN\n1\n2", "ecg"),
    "bad row first": ("time,ecg\n0,NaN\n1,2\n2,3", "ecg"),
    "text before a gap": ("label,ecg\na,NaN\n\n1,2", "ecg"),
    "bad value after details": (WATCH + "1\n2\noops\n4", "ecg"),
    "unquoted decimal commas": (WATCH + "-12,5\n13,25", "ecg"),
    "thousands and decimals": ("time;ecg\n0;1.234,5\n1;2", "ecg"),
    "mixed decimal signs": ("time;ecg\n0;1.234\n1;0,5", "ecg"),
    "quoted comma in a comma file": ('time,ecg\n0,"1,234"\n1,2', "ecg"),
    "missing value": ("time;ecg\n0;0,1\n1", "ecg"),
    "unknown column": (WATCH + "1\n2", "time"),
    "repeated column": ("ecg;ecg\n1;2", "ecg"),
}
