**Title**: Athletes analytics

**Tech stack** (new things):

- dbt

- AWS

- Open-weight LLM

  - **Interpret the training session**. The category, and specifics of the training is given as context, so that it can give us insights about the execution of the training. For example:

    1. The training of 10x200 and 2x1000 in which I went to hard in the 200 and then I was dead for the 2x1000, it should detect it, and give me insights about it. 
    2. The fartlek training I did on pistas UB. It was pretty consistent, but maybe I could have given a bit more. 

    -  In general give insights, like you started too hard and then you decrease, or you were able to lower the HR during the rest...

  - Based on the insights about the execution, it could tell me if it was well executed or not.

**Data:**
By looking at strava in the laptop, I care about the following data:

Relevant:

- Laps tab: Whole table. Detect and remove very small laps, that are basically errors from pressing the watch more than once.
  - Endpoint: GET /activities/{id} (laps field)

- Overview: Date, place, distance, moving time, elevation, elapsed time, calories, weather, splits.
  - Endpoint: GET /activities/{id}

 - From the plot: At each moment: Elevation, grade, heart rate and distance.
   - Endpoint: GET /activities/{id}/streams

- Private notes: Training info. Structure I will follow:
  - Endpoint: GET /activities/{id} (under private_note field)

  - First line: Big title of training (triangular, fartlek, caco...)

  - Second line: Here it will go the training logic (written in a minimalistic way). I think I will skip the warm-up and the cool-down.

    Example: 4x(4' uphill R3 + 2' downhill R2 + 1' stopped + 2' flat R3 + 1' stopped).

Rejected: 

- Best efforts tab, segments, analysis
- Overview: Pace, Relative effort.



**Train2Go**: The trainer Neus does not have standardized the way of putting the trainings. Basically for the same training, she uses different text...

Example: 

![image-20261126102152883](./assets/image-20261126102152883.png)

![image-20261126102205735](./assets/image-20261126102205735.png)

**Goal**: 

- Here we will start simple. I just want to have a dashboard in which I can:
  1. See the insights the LLM generated about the training.
  2. Filter by type of training, and being able to see the trends for that kind of training. For example I wanna know if when doing this triangular training, I have improved 4x(4' uphill R3 + 2' downhill R2 + 1' stopped + 2' flat R3 + 1' stopped) over time.
- Over time I can apply math concepts with the data, but I want to start simple.

**Private Notes**:
- First line: Type of activity
- Second line, details using R0-R4 notation