"""The numbers of the rules. RULES.md tells where they come from."""

SHORTEST_GAME = 3               # seconds; one that ends sooner does not count

# TP, the points that the shop takes.
START_POINTS = 1000             # what Season 2 gave everyone
DAILY_POINTS = 2000             # what games bring in a day; after that 1 a game
WIN_TP = 6                      # the first place; each one after it brings 1 less
HOST_TP = 1                     # more for the host of a plus or super room
GOLD_COIN_TP = 5                # % more with the gold coin emblem shown
GRADE_REWARD = 50               # for each grade reached for the first time
PLAY_TP_FROM = 1800046800        # 2027-01-16 06:00 Seoul
PLAY_TP = {30: 100, 40: 100, 60: 300}  # raise the day's bonus to 100, 200, then 500 TP
STREAK_TP = (10, 15, 20, 25, 30, 40, 60)  # first qualifying match on each day of a week

# 내공, the rating.
PLACE_RATING = 5                # below 영웅: a game, and as much for each player placed behind
LEAVE_LOSS = 50                 # what leaving a game costs, besides the place
PLUS_HOST_BONUS = 20            # % more for the host of a plus room
SUPER_HOST_BONUS = 50           # and of a super room

# The web site's: schools, attendance, T-stamps.
SCHOOL_DAYS = 30                # until a player may enter another school
ATTENDANCE = {                  # gifts for so many days with a game in a month
    10: "PD0TT30065D030", 20: "PD0TT20055D030", 28: "PD0TT20056D030"}
STAMP_GAMES = 10                # that bring a stamp

DAILY_ROOMS = 12                # rooms a player may create without a room host item
GIFT_DAYS = 365                 # how long the gift box keeps a gift; the client hides older ones
CLUB_LEAST = 100                # TP that joining a club costs, whatever comes back for the days
                                # left of what it replaces; the client shows no less
