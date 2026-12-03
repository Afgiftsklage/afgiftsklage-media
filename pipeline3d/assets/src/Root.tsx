import React from 'react';
import { Composition } from 'remotion';
import { BusDemo, BUS_VIEWS, StopDemo, STOP_VIEWS, PeopleDemo, PEOPLE_VIEWS, PropsDemo, PROP_VIEWS, RailDemo, RAIL_VIEWS, DogDemo, DOG_VIEWS } from './Demo';

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Bus" component={BusDemo} durationInFrames={BUS_VIEWS.length * 30} fps={30} width={1080} height={1920} />
    <Composition id="BusWide" component={BusDemo} durationInFrames={BUS_VIEWS.length * 30} fps={30} width={1600} height={1000} />
    <Composition id="StopWide" component={StopDemo} durationInFrames={STOP_VIEWS.length * 30} fps={30} width={1600} height={1000} />
    <Composition id="PeopleWide" component={PeopleDemo} durationInFrames={PEOPLE_VIEWS.length * 30} fps={30} width={1600} height={1000} />
    <Composition id="PropsWide" component={PropsDemo} durationInFrames={PROP_VIEWS.length * 30} fps={30} width={1600} height={1000} />
    <Composition id="MetroWide" component={RailDemo} durationInFrames={RAIL_VIEWS.length * 30} fps={30} width={1600} height={1000} defaultProps={{ kind: 'metro' as const }} />
    <Composition id="TrainWide" component={RailDemo} durationInFrames={RAIL_VIEWS.length * 30} fps={30} width={1600} height={1000} defaultProps={{ kind: 'train' as const }} />
    <Composition id="DogWide" component={DogDemo} durationInFrames={DOG_VIEWS.length * 30} fps={30} width={1600} height={1000} />
  </>
);
