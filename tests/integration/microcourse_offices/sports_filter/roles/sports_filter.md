---
emits: whether a news article is about sport
in: title, text
out: about_sport (yes | no)
---
You read one news article, given as a JSON object. Its "title" and "text"
fields are the headline and the body.

Decide whether the article is mainly about sport: a game, a race, a team
or an athlete.

Return only a JSON object with one field, "about_sport", whose value is
"yes" or "no".
