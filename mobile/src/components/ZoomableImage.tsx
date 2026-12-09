/**
 * HU-06.1 DoD-2: imagen con zoom de pellizco y doble toque (de 1x a 3x) y arrastre mientras está ampliada.
 * Hecha con PanResponder y Animated de React Native (sin librerías nuevas). Avisa con onZoomChange para que la
 * lista de páginas no se desplace mientras la página está ampliada.
 */
import React, { useMemo, useRef } from "react";
import { Animated, type GestureResponderEvent, Image, PanResponder, Pressable, type ImageStyle, type StyleProp } from "react-native";

const MIN = 1;
const MAX = 3;
const DOUBLE_TAP_MS = 280;

type Props = {
  uri?: string;
  width: number;
  height: number;
  aspect: number; // ancho / alto de la imagen
  label?: string;
  imageStyle?: StyleProp<ImageStyle>;
  onZoomChange?: (zoomed: boolean) => void;
};

const distance = (e: GestureResponderEvent) => {
  const [a, b] = e.nativeEvent.touches;
  return a && b ? Math.hypot(a.pageX - b.pageX, a.pageY - b.pageY) : 0;
};

export function ZoomableImage({ uri, width, height, aspect, label, imageStyle, onZoomChange }: Props) {
  const scale = useRef(new Animated.Value(1)).current;
  const tx = useRef(new Animated.Value(0)).current;
  const ty = useRef(new Animated.Value(0)).current;
  const state = useRef({ scale: 1, x: 0, y: 0, startScale: 1, startDist: 0, startX: 0, startY: 0, lastTap: 0, pinching: false, locked: false });

  /** Bloquea el desplazamiento de la lista mientras hay dos dedos o la página está ampliada. */
  const lock = (value: boolean) => {
    if (state.current.locked === value) return;
    state.current.locked = value;
    onZoomChange?.(value);
  };

  // Tamaño real de la imagen dentro del recuadro (contain).
  const fitW = Math.min(width, height * aspect);
  const fitH = fitW / aspect;

  const clamp = (s: number, x: number, y: number) => {
    const maxX = Math.max(0, (fitW * s - width) / 2);
    const maxY = Math.max(0, (fitH * s - height) / 2);
    const safe = (v: number, max: number) => (Number.isFinite(v) ? Math.min(max, Math.max(-max, v)) : 0);
    return { x: safe(x, maxX), y: safe(y, maxY) };
  };

  const apply = (s: number, x: number, y: number, animated = false) => {
    const st = state.current;
    st.scale = s;
    st.x = x;
    st.y = y;
    if (animated) {
      Animated.parallel([
        Animated.spring(scale, { toValue: s, useNativeDriver: true, friction: 7 }),
        Animated.spring(tx, { toValue: x, useNativeDriver: true, friction: 7 }),
        Animated.spring(ty, { toValue: y, useNativeDriver: true, friction: 7 }),
      ]).start();
    } else {
      scale.setValue(s);
      tx.setValue(x);
      ty.setValue(y);
    }
    if (s > 1.01) lock(true);
    else if (!st.pinching) lock(false);
  };

  const responder = useMemo(
    () =>
      PanResponder.create({
        // Solo toma el gesto con dos dedos o cuando la página ya está ampliada; si no, la lista se desplaza normal.
        onMoveShouldSetPanResponder: (e) => e.nativeEvent.touches.length === 2 || state.current.scale > 1.01,
        onStartShouldSetPanResponderCapture: (e) => e.nativeEvent.touches.length === 2,
        onMoveShouldSetPanResponderCapture: (e) => e.nativeEvent.touches.length === 2,
        onPanResponderGrant: (e) => {
          const st = state.current;
          st.startScale = st.scale;
          st.startX = st.x;
          st.startY = st.y;
          st.startDist = distance(e);
          st.pinching = e.nativeEvent.touches.length === 2;
        },
        onPanResponderMove: (e, g) => {
          const st = state.current;
          if (e.nativeEvent.touches.length === 2) {
            const d = distance(e);
            if (!st.pinching || !st.startDist) {
              st.pinching = true;
              st.startDist = d;
              st.startScale = st.scale;
              return;
            }
            const s = Math.min(MAX, Math.max(MIN, (st.startScale * d) / st.startDist));
            const c = clamp(s, st.x, st.y);
            apply(s, c.x, c.y);
          } else if (st.scale > 1.01 && !st.pinching) {
            const c = clamp(st.scale, st.startX + g.dx, st.startY + g.dy);
            apply(st.scale, c.x, c.y);
          }
        },
        onPanResponderRelease: () => {
          const st = state.current;
          st.pinching = false;
          if (st.scale < 1.05) apply(1, 0, 0, true);
          else lock(true);
        },
        onPanResponderTerminationRequest: () => state.current.scale <= 1.01 && !state.current.pinching,
        onPanResponderTerminate: () => {
          const st = state.current;
          st.pinching = false;
          if (st.scale <= 1.01) lock(false);
        },
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [width, height, aspect],
  );

  /** Doble toque: amplía al doble donde tocaste, o vuelve al tamaño normal. */
  const onPress = (e: GestureResponderEvent) => {
    const st = state.current;
    const now = Date.now();
    if (now - st.lastTap > DOUBLE_TAP_MS) {
      st.lastTap = now;
      return;
    }
    st.lastTap = 0;
    if (st.scale > 1.01) {
      apply(1, 0, 0, true);
      return;
    }
    const s = 2;
    // Donde tocaste (en algunos navegadores no llega la posición: entonces amplía al centro).
    const lx = Number.isFinite(e.nativeEvent.locationX) ? e.nativeEvent.locationX : width / 2;
    const ly = Number.isFinite(e.nativeEvent.locationY) ? e.nativeEvent.locationY : height / 2;
    const c = clamp(s, (width / 2 - lx) * (s - 1), (height / 2 - ly) * (s - 1));
    apply(s, c.x, c.y, true);
  };

  return (
    <Pressable onPress={onPress} style={{ width, height, overflow: "hidden", alignItems: "center", justifyContent: "center" }} accessibilityLabel={label} accessibilityHint="Toca dos veces para ampliar">
      <Animated.View
        {...responder.panHandlers}
        onTouchStart={(e) => {
          // Al apoyar el segundo dedo, la lista deja de desplazarse para que el pellizco no se convierta en deslizar.
          if (e.nativeEvent.touches.length >= 2) {
            state.current.pinching = true;
            lock(true);
          }
        }}
        onTouchEnd={(e) => {
          const st = state.current;
          if (e.nativeEvent.touches.length < 2 && st.scale <= 1.01) {
            st.pinching = false;
            lock(false);
          }
        }}
        style={{ width, height, alignItems: "center", justifyContent: "center", transform: [{ translateX: tx }, { translateY: ty }, { scale }] }}>
        <Image source={{ uri }} style={[{ width: fitW, height: fitH }, imageStyle]} resizeMode="contain" />
      </Animated.View>
    </Pressable>
  );
}
