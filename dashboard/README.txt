SILICON ANODE CAPACITY EXPLORER

HOW TO OPEN IT
Double click index.html in this folder. It opens in your web browser.
It needs no internet and no extra programs. All numbers are inside the file.

HOW TO REBUILD IT
If the files in the outputs folder change, open a terminal in the RP folder and type:
    python make_dashboard.py
This writes a fresh dashboard/index.html.
To check the question box answers, type:
    node tests/check_dashboard.js

HOW TO PUT IT ON THE INTERNET FOR FREE
Option A: GitHub Pages
1. Make a new repository on github.com.
2. Upload (push) the dashboard folder to it.
3. In the repository open Settings, then Pages.
4. Under "Branch" choose your branch (for example main) and the folder
   (/root if index.html is at the top, or /docs if you put it there). Click Save.
5. After a minute GitHub shows your link, for example
   https://yourname.github.io/yourrepository/

Option B: Netlify Drop
1. Open app.netlify.com/drop in your browser.
2. Drag the whole dashboard folder onto the page.
3. Netlify gives you a link straight away. Make a free account to keep it.

IMPORTANT
A free link like this is public. Anyone who has the link can open the page,
unless you choose a private setting (a private GitHub repository needs a paid plan
for Pages, and Netlify can add a password on paid plans).
The page only contains the published Zenodo data (CC BY 4.0) and the fitted curves.
