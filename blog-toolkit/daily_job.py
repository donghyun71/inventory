"""매일 1회 실행: 순위 기록 + 급상승 키워드 감지 + 텔레그램 리포트.

    python daily_job.py
"""
from toolkit import notify, report

if __name__ == "__main__":
    text = report.run()
    print(text)
    if notify.send(text):
        print("\n텔레그램으로 보냈어요.")
