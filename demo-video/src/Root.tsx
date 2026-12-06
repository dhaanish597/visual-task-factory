import React from "react";
import { Composition } from "remotion";
import { VeriVisDemo } from "./VeriVisDemo";
import { Scene1Intro } from "./scenes/Scene1Intro";
import { Scene8Outro } from "./scenes/Scene8Outro";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="VeriVisDemo"
        component={VeriVisDemo}
        durationInFrames={3600}
        fps={30}
        width={1920}
        height={1080}
      />
      <Composition
        id="Scene1Intro"
        component={() => <Scene1Intro standalone />}
        durationInFrames={240}
        fps={30}
        width={1920}
        height={1080}
      />
      <Composition
        id="Scene8Outro"
        component={() => <Scene8Outro standalone />}
        durationInFrames={240}
        fps={30}
        width={1920}
        height={1080}
      />
    </>
  );
};
