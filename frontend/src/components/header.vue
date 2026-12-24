<script>
</script>
<template>
    <header>
        <h1 id="title">Visions United</h1> 
        <!-- <div class="profile-container">
            <img id="pic" src="../assets/kirby.png"></img>
        </div> -->
        <button id="sign-in"> Sign In </button>
        <nav>
            <router-link to="/">Home</router-link>
            <router-link to="/book">Book</router-link>
            <router-link to="/login">Login</router-link>
            <router-link to="/register">Register</router-link>
            <router-link to="/profile">Profile</router-link>
            <router-link to="/reservations">Reservations</router-link>
            <router-link to="/Room">Rooms</router-link>
        </nav>
        
    </header>
</template>
<style>

header{
    background-color: #cdf7f6ff;
    display:grid;
    grid-template-areas:
    "title profile"
    "navigation navigation";
}
#title{
    font-family:'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    grid-area: title; 
    margin-top:10px;
}

nav {
  display: flex;      
  align-items: center;
  gap:10px;
  grid-area: navigation; 
}

/* For profile picture */
.dot {
  height: 45px;
  width: 45px;
  background-color: #bbb;
  border-radius: 50%;
  display: inline-block;
}

.profile-container{
    width:45px;
    height:45px;
    border-radius: 50%;
    border:1px solid black;
    background-color: #bbb;
    grid-area: profile;    
    margin-top: 10px;
}

.profile-container img{
    width:45px;
    height:45px;
    border-radius: 50%;
}

#sign-in{
    height: 35px;
    border-radius:10px;
    margin: 20px;
    transition-duration:0.4s;
}

#sign-in:hover{
    background-color: #bbb;
    color:white;
}

/* potentially make theses classes */
h1{
    margin-left:10px
}
nav{
    margin-left:10px
}
</style>