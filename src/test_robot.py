from reachy_mini import ReachyMini

#Reachy mini 99! 01377
with ReachyMini(
    host="145.101.105.147",
    connection_mode="network",
    media_backend="no_media"
) as mini:
    print("Connected to Reachy Mini")
    
    # Wiggle antennas
    print("Wiggling antennas...")
    mini.goto_target(antennas=[0.5, -0.5], duration=0.5)
    mini.goto_target(antennas=[-0.5, 0.5], duration=0.5)
    mini.goto_target(antennas=[0, 0], duration=0.5)

    print("Done!")