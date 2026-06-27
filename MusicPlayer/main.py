import os
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "hide"
import pygame

def play_music(folder , song_name):
    file_path = os.path.join(folder , song_name)

    if not os.path.exists(file_path):
        print(" File Not Found ")
        return
    
    pygame.mixer.music.load(file_path)
    pygame.mixer.music.play()

    print(f"\n Now Playing {song_name} ")
    print("Commands: [P]ause , [R]esume , [S]top ")

    while True:

        command = input("> ").upper()

        if command == "P":
            pygame.mixer.music.pause()
            print(" Paused ")
        elif command == "R":
            pygame.mixer.music.unpause()
            print(" Resumed ")
        elif command == "S":
            pygame.mixer.music.stop()
            print(" Stopped ")
            return
        else:
            print(" Invalid Command ")

def main():
    
    try:
        pygame.mixer.init()
    except pygame.error as e:
        print("Audio Initialization Failed ",e)
        return
    
    folder = "Music"

    if not os.path.isdir(folder):
        print(f" Folder {folder} Does Not Exist ")
        return
    
    mp3_files = [ file for file in os.listdir(folder) if file.endswith(".mp3") ]
    
    if not mp3_files:
        print(" No Mp3 files Found ")

    while True :
        print("********* MP3 PLAYER *********")
        print("Songs List :")
        for index , song in enumerate(mp3_files , start=1):
            print(f"{index}. {song}")
        
        choice_input = input("\n Enter The Song Num To Play Or 'Q' to Quit ")

        if choice_input.upper() == 'Q':
            print("Thank You For Using This Application \n")
            break
        
        if not choice_input.isdigit():
            print(" Enter a Valid Number \n")
            continue

        choice_input = int(choice_input) - 1
        
        if 0 <= choice_input < len(mp3_files):
            play_music(folder,mp3_files[choice_input])
        else:
            print(" Invalid Choice \n")

if __name__ == "__main__":
    main()