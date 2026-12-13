import React, { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Switch, Text, View } from 'react-native';
import { SafeAreaProvider, useSafeAreaInsets } from 'react-native-safe-area-context';
import { MaterialIcons } from '@expo/vector-icons';
import { StatusBar } from 'expo-status-bar';

const C = {
  bg: '#F7F5EF',
  ink: '#2A2340',
  muted: '#6B6778',
  purple: '#6D3FC8',
  lavender: '#E8DEF8',
  greenBg: '#DCEBDC',
  greenInk: '#2F6B3A',
  orangeBg: '#FBE3D0',
  orangeInk: '#8A4B1F',
};

type IconName = React.ComponentProps<typeof MaterialIcons>['name'];

type Routine = {
  title: string;
  trigger: string;
  action: string;
  icon: IconName;
  iconBg: string;
  iconColor: string;
  enabled: boolean;
};

const INITIAL_ROUTINES: Routine[] = [
  {
    title: 'Retour à la maison',
    trigger: "Quand j'arrive chez moi",
    action: 'Allumer les lumières',
    icon: 'location-on',
    iconBg: C.orangeBg,
    iconColor: C.orangeInk,
    enabled: true,
  },
  {
    title: 'Factures bien rangées',
    trigger: 'Quand une facture arrive',
    action: "L'enregistrer dans Drive",
    icon: 'mail-outline',
    iconBg: C.lavender,
    iconColor: C.purple,
    enabled: true,
  },
];

const TABS: { label: string; icon: IconName }[] = [
  { label: 'Accueil', icon: 'home' },
  { label: 'Routines', icon: 'account-tree' },
  { label: 'Explorer', icon: 'explore' },
  { label: 'Services', icon: 'grid-view' },
];

export default function App() {
  return (
    <SafeAreaProvider>
      <StatusBar style="dark" />
      <HomeScreen />
    </SafeAreaProvider>
  );
}

function HomeScreen() {
  const insets = useSafeAreaInsets();
  const [tab, setTab] = useState(0);
  const [routines, setRoutines] = useState<Routine[]>(INITIAL_ROUTINES);

  const activeCount = routines.filter((r) => r.enabled).length;

  const toggle = (index: number, value: boolean) =>
    setRoutines((rs) => rs.map((r, i) => (i === index ? { ...r, enabled: value } : r)));

  return (
    <View style={s.screen}>
      <ScrollView
        contentContainerStyle={{
          paddingTop: insets.top + 16,
          paddingHorizontal: 24,
          paddingBottom: 24,
        }}
      >
        {/* En-tête */}
        <View style={s.headerRow}>
          <Text accessibilityRole="header" style={s.logo}>
            AREA
          </Text>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Notifications"
            onPress={() => {}}
            style={s.bell}
          >
            <MaterialIcons name="notifications-none" size={24} color={C.ink} />
          </Pressable>
        </View>

        {/* Titre */}
        <Text style={s.heroTitle}>{'Moins de tâches.\nPlus de temps.'}</Text>
        <Text style={s.heroSub}>Bonjour Alex, tes routines prennent le relais.</Text>

        {/* Carte d'appel à l'action */}
        <View style={s.createCard}>
          <Text style={s.createTitle}>Et si ça se faisait tout seul ?</Text>
          <Text style={s.createSub}>Relie un déclencheur à une action.</Text>
          <Pressable accessibilityRole="button" onPress={() => {}} style={s.createButton}>
            <MaterialIcons name="add" size={24} color="#FFFFFF" />
            <Text style={s.createButtonText}>Créer une routine</Text>
          </Pressable>
        </View>

        {/* Mes routines */}
        <View style={s.routinesHeader}>
          <Text accessibilityRole="header" style={s.sectionTitle}>
            Mes routines
          </Text>
          <Text style={s.badge}>{`${activeCount} actives`}</Text>
        </View>

        {routines.map((r, i) => (
          <View key={r.title} style={s.routineCard}>
            <View
              importantForAccessibility="no-hide-descendants"
              style={[s.routineIcon, { backgroundColor: r.iconBg }]}
            >
              <MaterialIcons name={r.icon} size={24} color={r.iconColor} />
            </View>
            <View style={s.routineBody}>
              <Text style={s.routineTitle}>{r.title}</Text>
              <Text style={s.routineTrigger}>{r.trigger}</Text>
              <View style={s.routineActionRow}>
                <MaterialIcons name="arrow-forward" size={16} color={C.purple} />
                <Text style={s.routineAction}>{r.action}</Text>
              </View>
            </View>
            <Switch
              value={r.enabled}
              onValueChange={(v) => toggle(i, v)}
              trackColor={{ false: '#CAC4D0', true: C.purple }}
              thumbColor="#FFFFFF"
              accessibilityLabel={`Activer la routine ${r.title}`}
            />
          </View>
        ))}

        {/* Activité récente */}
        <Text accessibilityRole="header" style={s.recentTitle}>
          Pendant ce temps...
        </Text>
        <View style={s.recentRow}>
          <View importantForAccessibility="no-hide-descendants" style={s.recentIcon}>
            <MaterialIcons name="check" size={20} color={C.greenInk} />
          </View>
          <View style={{ flex: 1 }}>
            <Text style={s.recentMain}>Une facture rangée dans Drive</Text>
            <Text style={s.recentSub}>{"Il y a 12 min · Tout s'est bien passé"}</Text>
          </View>
        </View>
      </ScrollView>

      {/* Barre de navigation */}
      <View style={[s.bottomBar, { paddingBottom: Math.max(insets.bottom, 8) }]}>
        {TABS.map((t, i) => {
          const selected = i === tab;
          return (
            <Pressable
              key={t.label}
              accessibilityRole="tab"
              accessibilityState={{ selected }}
              onPress={() => setTab(i)}
              style={s.tabItem}
            >
              <View style={[s.pill, selected && s.pillActive]}>
                <MaterialIcons name={t.icon} size={24} color={selected ? C.purple : C.muted} />
              </View>
              <Text
                style={[
                  s.tabLabel,
                  { color: selected ? C.purple : C.muted, fontWeight: selected ? '700' : '500' },
                ]}
              >
                {t.label}
              </Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  screen: { flex: 1, backgroundColor: C.bg },

  headerRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  logo: { fontSize: 32, fontWeight: '800', letterSpacing: -1, color: C.ink },
  bell: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
  },

  heroTitle: { marginTop: 28, fontSize: 34, lineHeight: 39, fontWeight: '800', color: C.ink },
  heroSub: { marginTop: 8, fontSize: 14, color: C.muted },

  createCard: { marginTop: 20, padding: 20, borderRadius: 24, backgroundColor: C.lavender },
  createTitle: { fontSize: 20, fontWeight: '700', color: C.ink },
  createSub: { marginTop: 4, fontSize: 14, color: C.muted },
  createButton: {
    marginTop: 16,
    height: 52,
    borderRadius: 14,
    backgroundColor: C.purple,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  createButtonText: { fontSize: 16, fontWeight: '600', color: '#FFFFFF' },

  routinesHeader: {
    marginTop: 28,
    marginBottom: 14,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  sectionTitle: { fontSize: 22, fontWeight: '700', color: C.ink },
  badge: {
    paddingHorizontal: 14,
    paddingVertical: 6,
    borderRadius: 20,
    overflow: 'hidden',
    backgroundColor: C.greenBg,
    fontSize: 13,
    fontWeight: '600',
    color: C.greenInk,
  },

  routineCard: {
    marginBottom: 12,
    padding: 16,
    borderRadius: 24,
    backgroundColor: '#FFFFFF',
    flexDirection: 'row',
    alignItems: 'flex-start',
  },
  routineIcon: { width: 44, height: 44, borderRadius: 12, alignItems: 'center', justifyContent: 'center' },
  routineBody: { flex: 1, marginHorizontal: 14 },
  routineTitle: { fontSize: 16, fontWeight: '700', color: C.ink },
  routineTrigger: { marginTop: 2, fontSize: 13, color: C.muted },
  routineActionRow: { marginTop: 10, flexDirection: 'row', alignItems: 'center', gap: 6 },
  routineAction: { flexShrink: 1, fontSize: 13, fontWeight: '600', color: C.ink },

  recentTitle: { marginTop: 16, fontSize: 18, fontWeight: '700', color: C.ink },
  recentRow: { marginTop: 12, flexDirection: 'row', alignItems: 'center', gap: 12 },
  recentIcon: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: C.greenBg,
    alignItems: 'center',
    justifyContent: 'center',
  },
  recentMain: { fontSize: 14, fontWeight: '600', color: C.ink },
  recentSub: { marginTop: 2, fontSize: 12, color: C.muted },

  bottomBar: { flexDirection: 'row', backgroundColor: C.bg, paddingTop: 12 },
  tabItem: { flex: 1, alignItems: 'center', minHeight: 48 },
  pill: { width: 64, height: 32, borderRadius: 16, alignItems: 'center', justifyContent: 'center' },
  pillActive: { backgroundColor: C.lavender },
  tabLabel: { marginTop: 4, fontSize: 12 },
});
