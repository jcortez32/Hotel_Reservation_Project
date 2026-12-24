<script setup>
import theHeader from '../components/header.vue'
</script>
<template>
    <div id="home">
    <theHeader/>
    <aside>
        <p>Stuff</p>
        <p>Stuff</p>
        <p>Stuff</p>
        <p>Stuff</p>
    </aside>
    <main>
        <form id="search">
            <input type="text" placeholder="Where to?" class="search-input">
            <input type="text" placeholder="Select dates" class="search-input">
            <input type="text" placeholder="Guest Count" class="search-input">
            <button type="submit">Search</button>
        </form>
        <div class="rooms">
            <div class="room-showcase"></div>
            <div class="room-showcase"></div>
            <div class="room-showcase"></div>
        </div>
        
    </main>
    </div>
</template>

<style>

header { 
    display: flexbox;
    grid-area: header; 
    justify-content: space-between;
}

main{
    background-color: #8fb8de;
    grid-area: main;
}
aside{
    background-color: #9a94bc;
    grid-area: aside;
}

#home{
    display: grid;
    grid-template-areas:
        "header header"
        "main main"
        "aside aside";
    background-color: #e4e4e4;
    /* grid-template-columns: 2fr 1fr; */
    grid-template-rows: 1fr 5fr 3fr;
    padding: 5px;
    min-height: 100dvh;
}
.container div {
  background-color: white;
  padding: 10px;
}
.container div.header {
  grid-area: header;
  text-align: center;
}
.container div.menu {
  grid-area: menu;
}
.container div.content {
  grid-area: content;
}
.container div.footer {
  grid-area: footer;
  text-align: center;  
}

.room-showcase{
    height:350px;
    width:350px;
    background-color:#9a94bc;
    border-radius:5px;
    border:black;
    border-width:10px;        
    padding:20px;
}

#search{
  display: flex;
  justify-content: center;
  align-items: center;
}

.rooms{
    display:flex;
}
</style>