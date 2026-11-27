// PoC : page d'accueil "neuille" en Kotlin + Jetpack Compose (un seul fichier).
//
// Mise en place :
//  1. Android Studio > New Project > "Empty Activity" (Compose, Material 3), package com.example.neuille
//  2. Ajouter dans app/build.gradle(.kts) :
//       implementation("androidx.compose.material:material-icons-extended")
//  3. Remplacer MainActivity.kt par ce fichier, puis Run.

package com.example.neuille

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowForward
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Explore
import androidx.compose.material.icons.filled.GridView
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.outlined.AccountTree
import androidx.compose.material.icons.outlined.Explore
import androidx.compose.material.icons.outlined.GridView
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.LocationOn
import androidx.compose.material.icons.outlined.Mail
import androidx.compose.material.icons.outlined.Notifications
import androidx.compose.material.icons.filled.AccountTree
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val Bg = Color(0xFFF7F5EF)
private val Ink = Color(0xFF2A2340)
private val Muted = Color(0xFF6B6778)
private val Purple = Color(0xFF6D3FC8)
private val Lavender = Color(0xFFE8DEF8)
private val GreenBg = Color(0xFFDCEBDC)
private val GreenInk = Color(0xFF2F6B3A)
private val OrangeBg = Color(0xFFFBE3D0)
private val OrangeInk = Color(0xFF8A4B1F)

data class Routine(
    val title: String,
    val trigger: String,
    val action: String,
    val icon: ImageVector,
    val iconBg: Color,
    val iconColor: Color,
    val enabled: Boolean = true,
)

data class NavItem(val label: String, val icon: ImageVector, val selectedIcon: ImageVector)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            MaterialTheme(colorScheme = lightColorScheme(primary = Purple, background = Bg)) {
                HomeScreen()
            }
        }
    }
}

@Composable
fun HomeScreen() {
    var tab by remember { mutableIntStateOf(0) }
    val routines = remember {
        mutableStateListOf(
            Routine(
                "Retour à la maison", "Quand j'arrive chez moi", "Allumer les lumières",
                Icons.Outlined.LocationOn, OrangeBg, OrangeInk,
            ),
            Routine(
                "Factures bien rangées", "Quand une facture arrive", "L'enregistrer dans Drive",
                Icons.Outlined.Mail, Lavender, Purple,
            ),
        )
    }
    val activeCount = routines.count { it.enabled }

    Scaffold(
        containerColor = Bg,
        bottomBar = { BottomBar(selected = tab, onSelect = { tab = it }) },
    ) { padding ->
        Column(
            modifier = Modifier
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 24.dp, vertical = 16.dp),
        ) {
            Header()
            Spacer(Modifier.height(28.dp))
            Hero()
            Spacer(Modifier.height(20.dp))
            CreateCard()
            Spacer(Modifier.height(28.dp))
            RoutinesHeader(activeCount)
            Spacer(Modifier.height(14.dp))
            routines.forEachIndexed { index, routine ->
                RoutineCard(routine) { routines[index] = routine.copy(enabled = it) }
                Spacer(Modifier.height(12.dp))
            }
            Spacer(Modifier.height(16.dp))
            RecentActivity()
        }
    }
}

@Composable
fun Header() {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            "neuille",
            modifier = Modifier.semantics { heading() },
            fontSize = 32.sp,
            fontWeight = FontWeight.ExtraBold,
            letterSpacing = (-1).sp,
            color = Ink,
        )
        Surface(shape = CircleShape, color = Color.White) {
            IconButton(onClick = {}) {
                Icon(Icons.Outlined.Notifications, contentDescription = "Notifications", tint = Ink)
            }
        }
    }
}

@Composable
fun Hero() {
    Column {
        Text(
            "Moins de tâches.\nPlus de temps.",
            fontSize = 34.sp,
            lineHeight = 39.sp,
            fontWeight = FontWeight.ExtraBold,
            color = Ink,
        )
        Spacer(Modifier.height(8.dp))
        Text("Bonjour Alex, tes routines prennent le relais.", fontSize = 14.sp, color = Muted)
    }
}

@Composable
fun CreateCard() {
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .background(Lavender, RoundedCornerShape(24.dp))
            .padding(20.dp),
    ) {
        Text("Et si ça se faisait tout seul ?", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Ink)
        Spacer(Modifier.height(4.dp))
        Text("Relie un déclencheur à une action.", fontSize = 14.sp, color = Muted)
        Spacer(Modifier.height(16.dp))
        Button(
            onClick = {},
            modifier = Modifier.fillMaxWidth().height(52.dp),
            shape = RoundedCornerShape(14.dp),
            colors = ButtonDefaults.buttonColors(containerColor = Purple, contentColor = Color.White),
        ) {
            Icon(Icons.Filled.Add, contentDescription = null)
            Spacer(Modifier.width(8.dp))
            Text("Créer une routine", fontSize = 16.sp, fontWeight = FontWeight.SemiBold)
        }
    }
}

@Composable
fun RoutinesHeader(activeCount: Int) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            "Mes routines",
            modifier = Modifier.semantics { heading() },
            fontSize = 22.sp,
            fontWeight = FontWeight.Bold,
            color = Ink,
        )
        Text(
            "$activeCount actives",
            modifier = Modifier
                .background(GreenBg, RoundedCornerShape(20.dp))
                .padding(horizontal = 14.dp, vertical = 6.dp),
            fontSize = 13.sp,
            fontWeight = FontWeight.SemiBold,
            color = GreenInk,
        )
    }
}

@Composable
fun RoutineCard(routine: Routine, onToggle: (Boolean) -> Unit) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .background(Color.White, RoundedCornerShape(24.dp))
            .padding(16.dp),
        verticalAlignment = Alignment.Top,
    ) {
        Box(
            modifier = Modifier.size(44.dp).background(routine.iconBg, RoundedCornerShape(12.dp)),
            contentAlignment = Alignment.Center,
        ) {
            Icon(routine.icon, contentDescription = null, tint = routine.iconColor)
        }
        Column(modifier = Modifier.weight(1f).padding(horizontal = 14.dp)) {
            Text(routine.title, fontSize = 16.sp, fontWeight = FontWeight.Bold, color = Ink)
            Spacer(Modifier.height(2.dp))
            Text(routine.trigger, fontSize = 13.sp, color = Muted)
            Spacer(Modifier.height(10.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(
                    Icons.AutoMirrored.Filled.ArrowForward,
                    contentDescription = null,
                    modifier = Modifier.size(16.dp),
                    tint = Purple,
                )
                Spacer(Modifier.width(6.dp))
                Text(routine.action, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = Ink)
            }
        }
        Switch(
            checked = routine.enabled,
            onCheckedChange = onToggle,
            modifier = Modifier.semantics { contentDescription = "Activer la routine ${routine.title}" },
            colors = SwitchDefaults.colors(
                checkedThumbColor = Color.White,
                checkedTrackColor = Purple,
                checkedBorderColor = Purple,
            ),
        )
    }
}

@Composable
fun RecentActivity() {
    Column {
        Text(
            "Pendant ce temps...",
            modifier = Modifier.semantics { heading() },
            fontSize = 18.sp,
            fontWeight = FontWeight.Bold,
            color = Ink,
        )
        Spacer(Modifier.height(12.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(
                modifier = Modifier.size(36.dp).background(GreenBg, CircleShape),
                contentAlignment = Alignment.Center,
            ) {
                Icon(Icons.Filled.Check, contentDescription = null, modifier = Modifier.size(20.dp), tint = GreenInk)
            }
            Spacer(Modifier.width(12.dp))
            Column {
                Text("Une facture rangée dans Drive", fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = Ink)
                Spacer(Modifier.height(2.dp))
                Text("Il y a 12 min · Tout s'est bien passé", fontSize = 12.sp, color = Muted)
            }
        }
    }
}

@Composable
fun BottomBar(selected: Int, onSelect: (Int) -> Unit) {
    val items = listOf(
        NavItem("Accueil", Icons.Outlined.Home, Icons.Filled.Home),
        NavItem("Routines", Icons.Outlined.AccountTree, Icons.Filled.AccountTree),
        NavItem("Explorer", Icons.Outlined.Explore, Icons.Filled.Explore),
        NavItem("Services", Icons.Outlined.GridView, Icons.Filled.GridView),
    )
    NavigationBar(containerColor = Bg) {
        items.forEachIndexed { index, item ->
            NavigationBarItem(
                selected = selected == index,
                onClick = { onSelect(index) },
                icon = {
                    Icon(if (selected == index) item.selectedIcon else item.icon, contentDescription = null)
                },
                label = {
                    Text(
                        item.label,
                        fontSize = 12.sp,
                        fontWeight = if (selected == index) FontWeight.Bold else FontWeight.Medium,
                    )
                },
                colors = NavigationBarItemDefaults.colors(
                    selectedIconColor = Purple,
                    selectedTextColor = Purple,
                    unselectedIconColor = Muted,
                    unselectedTextColor = Muted,
                    indicatorColor = Lavender,
                ),
            )
        }
    }
}
