astichi_hole(__astichi_root__Root__)

@astichi_insert(__astichi_root__Root__, ref=Root)
def __astichi_root__Root__():
    source_a = 10
    source_b = 20
    astichi_hole(body)

    @astichi_insert(body, ref=Root.A)
    def __astichi_contrib__Root__body__0__A():
        astichi_import(source_a, bound=True)
        out = source_a
        astichi_export(out)
        astichi_keep(__astichi_assign__inst__A__name__out)
        astichi_export(__astichi_assign__inst__A__name__out)
        __astichi_assign__inst__A__name__out = out

    @astichi_insert(body, order=1, ref=Root.B)
    def __astichi_contrib__Root__body__1__B():
        astichi_import(source_b, bound=True)
        out = source_b
        astichi_export(out)
        astichi_keep(__astichi_assign__inst__B__name__out)
        astichi_export(__astichi_assign__inst__B__name__out)
        __astichi_assign__inst__B__name__out = out
    out_a = astichi_pass(__astichi_assign__inst__A__name__out, bound=True)
    out_b = astichi_pass(__astichi_assign__inst__B__name__out, bound=True)
    result = (out_a, out_b)
# astichi-provenance: eNrVWM1v40QUd5vYTZOmVTfZrmi10n5RFa3U3T0gDkigtgtCymKJLRIHuho58aTjJPVE/tg2ByQufBzmBOYIEtz5F7hzhBP/Av8DB97Y48R2xo0TulQbqXU8896b937ze+9N5kv1h5+2lPDDSobrBUz7mJr+AAffB7r+dfA8+CLYY+U2NUfBi2CPKKz8wcXQ4bNfiUn1pTHwccCnjozBIFTUv4k1u77dCed04yxtdNkyA7YGa1odYiFCYU1W6ngXofQzapgg/RYXZZsolnKdDupaXPLOKR2Y/P1Rm/q2aTgjNDRcF+GLIXW8/eEocNtMG1g2tmnQWmbVDh0g2u262AtaCqti20ST2XX+mpSokzvkrt9mZcM5dSFycnPsOHmDbaGxRw6lHkLPw/8B2SG3Q5e5ttsm91rL5H5LIQ/g+WZs02CVPh6dU8cMDUtlckYVVvsQ8PQsaj/FXcBnT48+Xgy3zVEmD8kuyK6C7/4Ztj1XIlkbUpfag1Ec3+4L2PqXhgPvgc6q/fPEJKv1z5GJu4Y/8MJ3tX8eyVUSo+CfFlFEO3Bd69ROM2HFAxXsTYNZcanvdDAyOHwKU4896uB476VAVgSQpA7ylSNqu55he0lykXqrysp9yzYDXSjX0liyNW80xLDnZxyhsVQW8Y8mEZBneZ63uefHaX9Lwlgp7e9nSReb5HNdiNaEaLzuiZ6xEU+sxnkHxjYSzjVSrpHtaSqWhbUyWFsT1nYzIRFNrlcXeptxJPshc5Mmb4yZKxt9kuEfeZvdnyRRh9qeY7XjPOLVBqHHCB0AL8k7WdV3I7qS93TyPjwO4O9IJ08nDCyGEVuPl7fOeM2Ykb3reZB9ItfbEHqNJGQKWxG5nyqFJZ5NTA0rWZBhybcRSZKuNKcKRJMvkBmSVpJmEV6XqO/NoHRpQulZYHA1TahV8+hdnYvek62Lyn1wOdtzt+5Xud5GmrwytjekbG/MF8W4+fUxHs6gXzMnBvZgkkZGWHYRsqAgQvIgxLsBQmI3ZxuPAy1Oo4LV6LfFYiN/vSK3L2N/uOhxgUXrM7kkW/pEl09gtm7iDnUM6H5wMIGTGPhVqHjZLp6ZATfmrPeKLAN+nCj+zEoOHEDCBrx64PHi7Xs41fAz+LAyr+3F3IRTF5gM2NJBwbAyo1ExlMXBVhzs+Y7tQsM/0VktPAMM4dRzJs5iV9S7niB0+Cp7F/luwWZlztGskvtNfrn2thRm2AItyfxfWpKsxr0GPYj8cdVt5/C1bzu9iyVFuYbOE697Dc2H/HNpt+mVpYhcdYfZS7cYFY7J2Mmeh1tLUeUp/tsjabS3ySOp9xrwyO1Vve2i4fZugyRbOly0T+EcNHp3uX+wX7178CW3M116ilchAaMf1RlCqcKSCpbUCaGKHFT5FYskVm6xIizOc5jjejeF3va8rSe56I7fnh4xskPJLEiCsFMYTtkvfU1Y0orC2ftTSi9NuKrNX5o0gaO2CI7JdSMcMyNGdiiJYzL6QjhqDnbhxkgC5IowtQKmtOQVj/qpP8zeSOLo0mkvDc/vUni44aowvCF8TKn9nau2KdS24kIplVoVUreSyCTDufWf6qzsYmoqvR4Wu3ycooWoiEUKYOGLSiNnWFLWJGJY3M3BoQJuAqOrxf1/AbDSTBs=
