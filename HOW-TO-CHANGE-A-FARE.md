# How to change a fare

You need only a web browser and the office's GitHub sign-in.

1. Open the website's project on GitHub.
2. Click the folder **content**, then the file **fares.csv**.
3. Click the pencil button (**Edit this file**).
4. Each line is one fare: from, to, adult price, child price. For example, `j1,j2,15,7` means Bhuvanghat to Retighat, 15 rupees for an adult and 7 for a child. The file **jetties.csv** shows which name belongs to j1, j2 and so on.
5. Change only the price. Type numbers only, with no ₹ sign. Keep the commas.
6. Click **Commit changes**, then **Commit changes** again.
7. Click **Actions** at the top and wait a few minutes.
   - **Green tick:** the website is updated. Open it and check the Fares page. If you still see the old price, reload the page.
   - **Red cross:** the website has **not** changed. Click the line with the red cross, then **publish**, then **Build the website**. It names the file, the row and what to fix. Fix it in the same way (steps 2 to 6).

To add a new fare, add a new line in the same order. Do not list the same From and To twice.
