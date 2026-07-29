"""
Seeds the database with:
  - a default admin account (admin@example.com / Admin@12345 — CHANGE IN PRODUCTION)
  - a few sample coding problems
  - a few sample question-bank items

Run with:  python seed.py
"""
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.coding import CodingProblem
from app.models.interview import QuestionBankItem
from app.models.user import User

Base.metadata.create_all(bind=engine)
db = SessionLocal()

try:
    if not db.query(User).filter(User.email == "admin@example.com").first():
        db.add(User(
            full_name="Platform Admin",
            email="admin@example.com",
            hashed_password=hash_password("Admin@12345"),
            role="admin",
        ))
        print("Created default admin: admin@example.com / Admin@12345 (change this password!)")

    if db.query(CodingProblem).count() == 0:
        db.add_all([
            CodingProblem(
                title="Two Sum",
                prompt="Given an array of integers `nums` and an integer `target`, return the indices of "
                       "the two numbers that add up to `target`. Function signature: two_sum(nums, target).",
                difficulty="easy",
                starter_code="def two_sum(nums, target):\n    pass\n",
                test_cases=[
                    {"input": [[2, 7, 11, 15], 9], "expected": [0, 1]},
                    {"input": [[3, 2, 4], 6], "expected": [1, 2]},
                ],
                tags=["two_sum", "arrays", "hash-map"],
            ),
            CodingProblem(
                title="Reverse a Linked List (as a list)",
                prompt="Given a list representing a singly linked list's values, return the values reversed. "
                       "Function signature: reverse_list(values).",
                difficulty="easy",
                starter_code="def reverse_list(values):\n    pass\n",
                test_cases=[
                    {"input": [[1, 2, 3, 4, 5]], "expected": [5, 4, 3, 2, 1]},
                    {"input": [[]], "expected": []},
                ],
                tags=["reverse_list", "linked-list"],
            ),
            CodingProblem(
                title="Valid Parentheses",
                prompt="Given a string containing just '(){}[]', determine if the input is valid "
                       "(every open bracket is closed by the same type, in the correct order). "
                       "Function signature: is_valid(s).",
                difficulty="medium",
                starter_code="def is_valid(s):\n    pass\n",
                test_cases=[
                    {"input": ["()[]{}"], "expected": True},
                    {"input": ["(]"], "expected": False},
                    {"input": ["{[]}"], "expected": True},
                ],
                tags=["is_valid", "stack"],
            ),
        ])
        print("Seeded 3 sample coding problems.")

    if db.query(QuestionBankItem).count() == 0:
        db.add_all([
            QuestionBankItem(interview_type="hr", category="motivation", difficulty="easy",
                              question_text="Why do you want to work at this company?"),
            QuestionBankItem(interview_type="behavioural", category="conflict", difficulty="medium",
                              question_text="Tell me about a time you disagreed with a teammate. How did you handle it?"),
            QuestionBankItem(interview_type="technical", category="databases", difficulty="medium",
                              question_text="Explain the difference between SQL and NoSQL databases, and when you'd choose each."),
            QuestionBankItem(interview_type="aptitude", category="logical-reasoning", difficulty="easy",
                              question_text="If all Bloops are Razzles and all Razzles are Lazzles, are all Bloops definitely Lazzles?"),
        ])
        print("Seeded 4 sample question-bank items.")

    db.commit()
finally:
    db.close()
