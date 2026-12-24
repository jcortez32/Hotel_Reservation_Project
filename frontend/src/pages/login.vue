<script setup>
import {ref} from 'vue'
import theHeader from '../components/header.vue'
const username = ref("name")
const password = ref("password")
</script>

<template>
    <theHeader/>
    <div class="bubble"> 
        <h3> Login </h3> 
        <p> Enter your username or email address to sign in </p>
        <input type="email" v-model="email" placeholder="Email" />
        <input type="password" v-model="password" placeholder="Password" />
        <button @click="login">Login</button>
    </div>
</template>

<style scoped>
.bubble{
    background-color: aqua;
}
</style>