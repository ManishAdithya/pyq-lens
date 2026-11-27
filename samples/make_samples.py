"""Generate six made-up Operating Systems papers (2019-2024) as PDFs.

The papers have patterns planted on purpose, so you can check that PYQ Lens
finds them:

* Deadlocks (banker's algorithm) and CPU scheduling numericals: every year
* Page replacement: every year, often almost word for word
* Virtualization / containers: absent early, appears in 2022-2024 (rising)
* File allocation methods: frequent early, gone recently (fading)
* Disk scheduling: 2019-2023 but missing in 2024 (should be flagged "due")

Run:  python samples/make_samples.py   (needs PyMuPDF from backend/requirements.txt)
"""

from pathlib import Path

import fitz

OUT = Path(__file__).resolve().parent

HEADER = """ABC INSTITUTE OF TECHNOLOGY
B.Tech (CSE) Semester End Examination - {month} {year}
Subject: Operating Systems (CS301)
Time: 3 Hours                                   Max. Marks: 70
Note: Answer ALL questions in Part A and any FIVE from Part B.
Assume suitable data wherever necessary.
"""

PAPERS = {
    2019: ("May", """PART A (5 x 2 = 10 Marks)
1. Define an operating system and list its main functions. [2]
2. What is a system call? [2]
3. What is a race condition? [2]
4. Define thrashing. [2]
5. What is a file control block? [2]
PART B (5 x 12 = 60 Marks)
6. a) Explain the different states of a process with a neat diagram. [6]
b) What is a process control block? Explain its contents. [6]
7. Consider the following processes with burst times P1=10, P2=1, P3=2, P4=1, P5=5 ms.
a) Draw Gantt charts for FCFS, SJF and Round Robin (quantum = 1) scheduling. [8]
b) Calculate the average waiting time for each algorithm. [4]
8. Explain the Banker's algorithm for deadlock avoidance with an example. [12]
9. Consider the page reference string 7, 0, 1, 2, 0, 3, 0, 4, 2, 3 with 3 frames. Find the number of page faults using FIFO, LRU and Optimal page replacement. [12]
10. Explain the contiguous, linked and indexed file allocation methods. [12]
11. Explain the FCFS, SSTF and SCAN disk scheduling algorithms with an example. [12]
"""),
    2020: ("December", """PART A (5 x 2 = 10 Marks)
1. What is a kernel? [2]
2. Differentiate between a process and a thread. [2]
3. What is a critical section? [2]
4. What is a page fault? [2]
5. What is seek time? [2]
PART B (5 x 12 = 60 Marks)
6. Explain the solution to the critical section problem using semaphores. Discuss the producer consumer problem. [12]
7. a) Compare preemptive and non-preemptive scheduling. [4]
b) For the processes P1=6, P2=8, P3=7, P4=3 ms, find the average waiting time using SJF and Round Robin (quantum 4). [8]
8. What is a deadlock? Explain the necessary conditions for deadlock and the Banker's algorithm. [12]
9. For the page reference string 1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5 with 3 frames, find the number of page faults using FIFO, LRU and Optimal page replacement. [12]
10. Explain the various file allocation methods with their advantages and disadvantages. [12]
11. Explain SCAN and C-SCAN disk scheduling algorithms. [12]
"""),
    2021: ("May", """PART A (5 x 2 = 10 Marks)
1. What are the services of an operating system? [2]
2. What is a context switch? [2]
3. Define deadlock. [2]
4. What is the purpose of a TLB? [2]
5. What is a directory? [2]
PART B (5 x 12 = 60 Marks)
6. Explain the dining philosophers problem and its solution using semaphores. [12]
7. Consider processes P1=24, P2=3, P3=3 ms. Draw the Gantt chart and calculate the average waiting time for FCFS, SJF and Round Robin (quantum 4) scheduling. [12]
8. Explain the Banker's algorithm with an example. How is a safe state determined? [12]
9. a) Explain paging with a neat diagram. [6]
b) Consider the page reference string 7, 0, 1, 2, 0, 3, 0, 4, 2, 3 with 3 frames. Find the number of page faults using FIFO and LRU page replacement. [6]
10. Explain the contiguous and linked file allocation methods. [12]
11. Explain the SSTF and LOOK disk scheduling algorithms with an example. [12]
"""),
    2022: ("December", """PART A (5 x 2 = 10 Marks)
1. What is multiprogramming? [2]
2. What is a thread? [2]
3. What is a semaphore? [2]
4. What is a hypervisor? [2]
5. Define segmentation. [2]
PART B (5 x 12 = 60 Marks)
6. Explain the readers writers problem using semaphores. [12]
7. Explain multilevel feedback queue scheduling. For processes P1=10, P2=4, P3=6 ms find the average waiting time using Round Robin with quantum 3. [12]
8. Explain deadlock detection and recovery. Explain the Banker's algorithm for deadlock avoidance. [12]
9. For the reference string 1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5 with 4 frames find the number of page faults using FIFO, LRU and Optimal page replacement. Explain Belady's anomaly. [12]
10. Explain virtualization. Compare type 1 and type 2 hypervisors. [12]
11. Explain the C-SCAN and C-LOOK disk scheduling algorithms. [12]
"""),
    2023: ("May", """PART A (5 x 2 = 10 Marks)
1. What is a system call? Give two examples. [2]
2. Differentiate between a process and a program. [2]
3. What is a monitor? [2]
4. What is a container? [2]
5. What is demand paging? [2]
PART B (5 x 12 = 60 Marks)
6. a) Explain the different states of a process with a diagram. [6]
b) Explain the contents of a process control block. [6]
7. Consider processes P1=5, P2=3, P3=8, P4=6 ms. Calculate the average waiting time and turnaround time using SJF, Priority and Round Robin (quantum 2) scheduling. [12]
8. Explain the Banker's algorithm for deadlock avoidance with an example. [12]
9. Consider the page reference string 7, 0, 1, 2, 0, 3, 0, 4, 2, 3 with 3 frames. Find the number of page faults using FIFO, LRU and Optimal page replacement. [12]
10. Explain virtual machines and containers. How does Docker differ from a virtual machine? [12]
11. Explain the SCAN and LOOK disk scheduling algorithms with an example. [12]
"""),
    2024: ("May", """PART A (5 x 2 = 10 Marks)
1. What is a kernel? Differentiate between monolithic and microkernel. [2]
2. What is a context switch? [2]
3. What is a race condition? [2]
4. What is a hypervisor? [2]
5. What is a TLB? [2]
PART B (5 x 12 = 60 Marks)
6. Explain the producer consumer problem using semaphores. [12]
7. For processes P1=8, P2=4, P3=9, P4=5 ms calculate the average waiting time using FCFS, SJF and Round Robin (quantum 3) scheduling. [12]
8. What is a deadlock? Explain the Banker's algorithm with an example. [12]
9. Find the number of page faults for the page reference string 1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5 with 3 frames using FIFO, LRU and Optimal page replacement. [12]
10. Explain virtualization and containers. Compare type 1 and type 2 hypervisors. [12]
11. Explain paging and segmentation with a neat diagram. [12]
"""),
}

SYLLABUS = """Unit 1: Introduction
OS functions and services: system call, kernel, operating system services, multiprogramming
Unit 2: Process Management
Processes and threads: process states, process control block, context switch, thread
CPU scheduling: FCFS, SJF, round robin, priority, waiting time, gantt chart, multilevel queue
Unit 3: Synchronization and Deadlocks
Process synchronization: critical section, semaphore, race condition, producer consumer, dining philosophers, readers writers, monitor
Deadlocks: banker's algorithm, safe state, deadlock avoidance, deadlock detection
Unit 4: Memory Management
Paging and segmentation: paging, segmentation, TLB, page table
Page replacement: FIFO, LRU, optimal, page faults, thrashing, Belady's anomaly, demand paging
Unit 5: Storage and Virtualization
File systems: file allocation, contiguous, linked, indexed, directory, file control block
Disk scheduling: SCAN, C-SCAN, SSTF, LOOK, seek time
Virtualization: virtual machine, hypervisor, container, docker
"""


def write_pdf(path: Path, text: str) -> None:
    doc = fitz.open()
    lines = text.splitlines()
    per_page = 48
    for start in range(0, len(lines), per_page):
        page = doc.new_page(width=595, height=842)  # A4
        y = 50
        for line in lines[start : start + per_page]:
            page.insert_text((45, y), line, fontsize=9.5, fontname="helv")
            y += 15
    doc.save(path)
    doc.close()


def main() -> None:
    for year, (month, body) in PAPERS.items():
        text = HEADER.format(month=month, year=year) + body
        # PDF lines need wrapping; long questions are split at ~105 chars.
        wrapped = []
        for line in text.splitlines():
            while len(line) > 105:
                cut = line.rfind(" ", 0, 105)
                wrapped.append(line[:cut])
                line = line[cut + 1 :]
            wrapped.append(line)
        write_pdf(OUT / f"OS_{year}_{month}.pdf", "\n".join(wrapped))
    (OUT / "OS_syllabus.txt").write_text(SYLLABUS, encoding="utf-8")
    print(f"Wrote {len(PAPERS)} papers and a syllabus to {OUT}")


if __name__ == "__main__":
    main()
