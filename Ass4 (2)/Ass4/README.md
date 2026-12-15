K-pop Idol MBTI Quiz

ITM 352 Capstone (Assignment 4) - Jorryn Orias, Mahea Alameida, Meigan Mitsuyoshi

Take a K-POP Idol personality quiz, get matched with a K-pop idol from BTS, CORTIS, or ILLIT, and then play a jump game as that idol.

Why we made this: 

We're K-pop fans, and most online personality quizzes just give you a result and stop there. We wanted your result to lead somewhere! MBTI is also a big part of K-pop culture, and fan sites list a type for almost every idol, so our app uses real data instead of guessing.

We started with a bigger K-pop Fan Hub idea and narrowed it down to one experience: quiz → idol match → game.

How to run it: 

1. Install Flask (the only package you need):
bash
pip install flask
2. Go to the project folder:
bash
cd Ass4pt2/Ass4
3. Start the app:
bash
python web_app.py
4. Your browser should then open to http://127.0.0.1:5000 by itself. If it doesn't, try and open that link.

*You need an internet connection, because the app pulls idol information from KProfiles.*

How to use it!
1. Create an account. Click Create an account and enter a username and password.
2. Take the quiz. Click Retake the MBTI test. Answer each statement from Strongly disagree to Strongly agree, then click Next.
3. See your type. The results page shows your four-letter MBTI type, what it means, and what each letter means.
4. Meet your idol! Your closest idol match is picked for you and shown with their picture. To see someone else, choose them from the list and click Show selected idol.
5. Play the game. Click Play K-pop Runner. Press Space (or tap) to jump over the blocks. If you crash, press R to restart.
6. Switch characters. Click Choose a different idol to play as someone else.

Features

1. Accounts
- Sign up, log in, and log out.
- You must be logged in to take the quiz or play, so your results are saved under your name.
- Accounts are saved in users.json. 


2. Personality quiz
- 8 questions, shuffled/randomized every time.
- Each statement is tied to one MBTI pair:

Pair         |  Letters
Energy	     |  Extraverted or Introverted
Information  |	Sensing or iNtuitive
Decisions	 |   Thinking or Feeling
Structure	 |  Judging or Perceiving

Agreeing adds points to one letter, and disagreeing adds points to the other. Stronger answers add more points.
Your scores are saved after every answer.

3. Idol match
- The app scrapes KProfiles to get each idol's real MBTI type for BTS, CORTIS, and ILLIT (total of 17 idols).
- scrape_idols.py visits the KProfiles member profile page for each group, finds every member's stage name and MBTI type, and saves them to idol_mbti.csv. It currently collects 17 idols:
    - BTS: RM, Jin, Suga, J-Hope, Jimin, V, Jungkook
    - CORTIS: Martin, James, Juhoon, Seonghyeon, Keonho
    - ILLIT: Yunah, Minju, Moka, Wonhee, Iroha
- Before scraping, the script checks the site's robots.txt to make sure scraping is allowed, and it waits one second between pages so it doesn't overload the site.
- It compares every idol's type to yours and counts how many letters are different.
- The idol with the fewest differences is your closest match. If an idol has your exact type, they're marked as an exact match.
- You can still pick any idol you want.

4. Idol character pictures
- Every idol has their own picture in static/idol_photos/png.
- Each file is named name.GROUP.png, for example jhope.BTS.png or iroha.ILLIT.png.
- The app turns the idol's name and group into that file name to find the right picture. Capital letters don't matter.

5. K-pop Runner game
- Your chosen idol is the character in the running game!
- Jump over colored blocks. Each block you pass adds a point.
- Your best score is saved in your browser.
- The game was first built in Pygame (GM1.py, GM2.py, GM3.py in the Ass4 folder), then rebuilt for the website so it runs in any browser.
- What each gm1.py does: 
    - gm1.py: first version, where the player jumps automatically in rounds 
    - gm2.py: adds obstacles to jump over
    - gm3.py: the full game with random obstacles, collisions, a score, restart with R, and score history saved to score_history.json
- The website version (static/game.js) is based on gm2.py: the same jump and collision rules, without the score.


6. Design
- We chose a purple theme for the main group, BTS. #borahae
- Additionally, we added aMontserrat font for headings and Poppins for everything else.
- Added buttons to take MBTI Quiz, choosing different characters, and for playing the running game.

Simple direction of files
Ass4pt2
├── web_app.py            # The main app: quiz, scraping, matching, results, game
├── auth.py               # Sign up, log in, log out
├── mbti.json             # Quiz questions and type descriptions
├── users.json            # Saved accounts
├── user_mbti.json        # Each user's quiz scores
├── static/
│   ├── style.css         # Colors and fonts
│   ├── game.js           # The K-pop Runner game
│   └── idol_photos/png/  # One picture for each idol
├── templates/            # The HTML pages
└── tests/
    └── test_web_app.py   # Automated tests

7. Class topics we used
Topic	            |    Where
Web app	            |   Flask pages, forms, logins, and sessions
Inputs and outputs  |	Forms and the keyboard in; your type, idol match, pictures, and scores out
Functions	        |   Each task is its own function, like score_idols() and get_default_idol_image_filename()
Data types  	    |   Lists, dictionaries, and tuples
File I/O	        |   Reading and saving JSON files and loading PNG files
Web scraping	    |   Getting idol names and MBTI types from KProfiles


8. The app shows a message instead of crashing when:

- The username is empty, too long, or already taken
- The passwords don't match, or the password is wrong
- Someone opens the quiz or game without logging in (they're sent to the login page)
- A quiz answer isn't one of the choices
- Someone picks an idol that isn't on the list
- One group's KProfiles page can't load (the other groups still show up)
- No idol pages can load (an error page appears)
- An idol's picture is missing (the message says which file to add)
- A picture can't load in the game

9. Testing

From our 6 automated tests, they pass and check that:

- The scraper finds names and MBTI types, including idols with two types
- Matching finds exact matches, or the closest ones if there's no exact match
- You can choose any idol from the list
- A logged-in user can retake the quiz or play the game
- Each idol gets the right picture file
- Every idol has a matching picture

10. Hands-on tests

We tested the following: 
- Create a new account	
- When you're logged in	
- Use a username that's taken	
- Enter the wrong password	
- Open the quiz while logged out	
- Sent to the login page
- Finish the quiz	
- Your type and idol match appear	
- Choosing a different idol	
- Your selected idol picture appearing	
- Press Space in the game	
- The character jumps	
- Hit a block, then press R	Game ends, then restarts
- Pick a new idol and play again	
- The character changing

11. User testing

Co-workers (From Jorryn and Mahea's work office) tried the website. 3 advisors said the results felt accurate, the visuals were clear, and it was easy to use and navigate.

12. Changes from our proposal
We planned	What we built	Why
BTS only	BTS, CORTIS, and ILLIT	More personality types have a match
A separate Pygame window	A game in the browser	Works on any computer
Only your assigned idol	Your match, plus any idol you choose	Fans wanted to pick their favorite
Game speeds up, profile pages, charts	Not added yet	Ideas for the future

13. Use of AI
Explained the use of  AI in our video and throughout our code. 

14. Team Member and What They Completed
Meigan Mitsuyoshi - Personality quiz, MBTI scoring, idol matching
Mahea =	K-pop Runner game (Pygame and website versions), testing, debugging and troubleshooting
Jorryn Orias - Idol character pictures, visualizations, site design, testing, READMe